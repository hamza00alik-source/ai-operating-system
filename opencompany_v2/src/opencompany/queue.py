"""Durable execution queue with leases, retries, and idempotent enqueueing."""
from __future__ import annotations
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from threading import RLock
from uuid import uuid4


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(value: datetime) -> str:
    return value.isoformat()


class ExecutionQueue:
    """SQLite-backed queue. A claimed job is protected by a renewable lease.

    Handlers must be idempotent: a worker can crash after performing an action
    but before acknowledging it, so an expired lease can cause redelivery.
    """
    def __init__(self, db: sqlite3.Connection, lock: RLock | None = None):
        self.db = db
        self.lock = lock or RLock()
        with self.lock:
            exists = self.db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='execution_jobs'"
            ).fetchone()
            if not exists:
                self.db.execute("""
                CREATE TABLE execution_jobs(
                  id TEXT PRIMARY KEY, task_id TEXT NOT NULL, generation INTEGER NOT NULL DEFAULT 1,
                  payload TEXT NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
                  max_attempts INTEGER NOT NULL, available_at TEXT NOT NULL,
                  lease_owner TEXT, lease_until TEXT, result TEXT, last_error TEXT,
                  created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                  UNIQUE(task_id, generation)
                )
                """)
            else:
                columns = {row["name"] for row in self.db.execute("PRAGMA table_info(execution_jobs)")}
                unique_task_only = False
                for index in self.db.execute("PRAGMA index_list(execution_jobs)"):
                    if index["unique"]:
                        index_name = index["name"].replace('"', '""')
                        indexed = [row["name"] for row in self.db.execute(
                            f'PRAGMA index_info("{index_name}")'
                        )]
                        if indexed == ["task_id"]:
                            unique_task_only = True
                            break
                if "generation" not in columns or unique_task_only:
                    self.db.execute("BEGIN IMMEDIATE")
                    try:
                        generation_expr = "generation" if "generation" in columns else "1"
                        self.db.execute("""
                        CREATE TABLE execution_jobs_new(
                          id TEXT PRIMARY KEY, task_id TEXT NOT NULL, generation INTEGER NOT NULL DEFAULT 1,
                          payload TEXT NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
                          max_attempts INTEGER NOT NULL, available_at TEXT NOT NULL,
                          lease_owner TEXT, lease_until TEXT, result TEXT, last_error TEXT,
                          created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                          UNIQUE(task_id, generation)
                        )
                        """)
                        self.db.execute(f"""
                        INSERT INTO execution_jobs_new(
                          id,task_id,generation,payload,state,attempts,max_attempts,available_at,
                          lease_owner,lease_until,result,last_error,created_at,updated_at
                        )
                        SELECT id,task_id,{generation_expr},payload,state,attempts,max_attempts,available_at,
                          lease_owner,lease_until,result,last_error,created_at,updated_at
                        FROM execution_jobs
                        """)
                        self.db.execute("DROP TABLE execution_jobs")
                        self.db.execute("ALTER TABLE execution_jobs_new RENAME TO execution_jobs")
                        self.db.commit()
                    except Exception:
                        self.db.rollback()
                        raise
            self.db.execute("""
            CREATE INDEX IF NOT EXISTS idx_execution_jobs_ready
              ON execution_jobs(state, available_at, created_at)
            """)
            self.db.commit()

    def enqueue(self, task_id: str, payload: dict, max_attempts: int = 3,
                generation: int = 1) -> str:
        """Idempotently enqueue one task generation without overwriting history.

        A caller must explicitly request generation N+1 to create a deliberate
        rerun. Generations must be sequential, and an earlier queued or leased
        generation blocks creation of a newer one.
        """
        if (not task_id or not isinstance(max_attempts, int) or isinstance(max_attempts, bool)
                or max_attempts < 1):
            raise ValueError("task_id and positive max_attempts are required")
        if not isinstance(generation, int) or isinstance(generation, bool) or generation < 1:
            raise ValueError("generation must be a positive integer")
        now = _stamp(_now())
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                existing = self.db.execute(
                    "SELECT id FROM execution_jobs WHERE task_id=? AND generation=?",
                    (str(task_id), generation),
                ).fetchone()
                if existing:
                    self.db.commit()
                    return existing["id"] if isinstance(existing, sqlite3.Row) else existing[0]
                prior = self.db.execute(
                    "SELECT MAX(generation) AS latest FROM execution_jobs WHERE task_id=?",
                    (str(task_id),),
                ).fetchone()
                latest = prior["latest"] if isinstance(prior, sqlite3.Row) else prior[0]
                expected = 1 if latest is None else int(latest) + 1
                if generation != expected:
                    raise ValueError(f"next execution generation must be {expected}")
                active = self.db.execute(
                    "SELECT 1 FROM execution_jobs WHERE task_id=? AND state IN ('queued','leased') LIMIT 1",
                    (str(task_id),),
                ).fetchone()
                if active:
                    raise ValueError("task already has an active execution generation")
                job_id = str(uuid4())
                self.db.execute("""INSERT INTO execution_jobs
                    (id,task_id,generation,payload,state,max_attempts,available_at,created_at,updated_at)
                    VALUES(?,?,?,?,'queued',?,?,?,?)""",
                    (job_id, str(task_id), generation, json.dumps(payload, sort_keys=True),
                     max_attempts, now, now, now))
                self.db.commit()
                return job_id
            except Exception:
                if self.db.in_transaction:
                    self.db.rollback()
                raise

    def claim(self, worker_id: str, lease_seconds: int = 60, agent_id: str | None = None):
        if not worker_id or lease_seconds < 1:
            raise ValueError("worker_id and positive lease_seconds are required")
        now_dt = _now()
        now = _stamp(now_dt)
        lease_until = _stamp(now_dt + timedelta(seconds=lease_seconds))
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                # Expired leases are requeued unless the attempt budget is spent.
                self.db.execute("""UPDATE execution_jobs SET
                    state=CASE WHEN attempts>=max_attempts THEN 'dead' ELSE 'queued' END,
                    lease_owner=NULL, lease_until=NULL, updated_at=?
                    WHERE state='leased' AND lease_until<=?""", (now, now))
                if agent_id is None:
                    # General workers may only claim jobs without an agent assignment.
                    row = self.db.execute("""SELECT id FROM execution_jobs
                        WHERE state='queued' AND available_at<=?
                          AND json_extract(payload, '$.agent_id') IS NULL
                        ORDER BY created_at,id LIMIT 1""", (now,)).fetchone()
                else:
                    # Agent-scoped workers may only claim jobs explicitly assigned to them.
                    row = self.db.execute("""SELECT id FROM execution_jobs
                        WHERE state='queued' AND available_at<=?
                          AND json_extract(payload, '$.agent_id')=?
                        ORDER BY created_at,id LIMIT 1""", (now, agent_id)).fetchone()
                if row is None:
                    self.db.commit()
                    return None
                job_id = row["id"] if isinstance(row, sqlite3.Row) else row[0]
                self.db.execute("""UPDATE execution_jobs SET state='leased',
                    lease_owner=?,lease_until=?,attempts=attempts+1,updated_at=?
                    WHERE id=? AND state='queued'""",
                    (worker_id, lease_until, now, job_id))
                claimed = self.db.execute("SELECT * FROM execution_jobs WHERE id=?", (job_id,)).fetchone()
                self.db.commit()
                return dict(claimed)
            except Exception:
                self.db.rollback()
                raise

    def heartbeat(self, job_id: str, worker_id: str, claim_attempt: int, lease_seconds: int = 60) -> bool:
        if lease_seconds < 1:
            raise ValueError("lease_seconds must be positive")
        now_dt = _now()
        with self.lock:
            cur = self.db.execute("""UPDATE execution_jobs SET lease_until=?,updated_at=?
                WHERE id=? AND state='leased' AND lease_owner=? AND attempts=? AND lease_until>?""",
                (_stamp(now_dt + timedelta(seconds=lease_seconds)), _stamp(now_dt),
                 job_id, worker_id, claim_attempt, _stamp(now_dt)))
            self.db.commit()
            return cur.rowcount == 1

    def complete(self, job_id: str, worker_id: str, result: dict, claim_attempt: int) -> bool:
        now = _stamp(_now())
        with self.lock:
            cur = self.db.execute("""UPDATE execution_jobs SET state='completed',
                result=?,lease_owner=NULL,lease_until=NULL,updated_at=?
                WHERE id=? AND state='leased' AND lease_owner=? AND attempts=? AND lease_until>?""",
                (json.dumps(result, sort_keys=True), now, job_id, worker_id, claim_attempt, now))
            self.db.commit()
            return cur.rowcount == 1

    def fail(self, job_id: str, worker_id: str, error: str, claim_attempt: int, retry_delay_seconds: int = 0) -> bool:
        if retry_delay_seconds < 0:
            raise ValueError("retry delay cannot be negative")
        now_dt = _now()
        now = _stamp(now_dt)
        with self.lock:
            row = self.db.execute("""SELECT attempts,max_attempts FROM execution_jobs
                WHERE id=? AND state='leased' AND lease_owner=? AND attempts=? AND lease_until>?""",
                (job_id, worker_id, claim_attempt, now)).fetchone()
            if row is None:
                return False
            exhausted = row["attempts"] >= row["max_attempts"]
            state = "dead" if exhausted else "queued"
            available = _stamp(now_dt + timedelta(seconds=retry_delay_seconds))
            cur = self.db.execute("""UPDATE execution_jobs SET state=?,available_at=?,
                last_error=?,lease_owner=NULL,lease_until=NULL,updated_at=?
                WHERE id=? AND state='leased' AND lease_owner=? AND attempts=? AND lease_until>?""",
                (state, available, str(error)[:2000], _stamp(now_dt), job_id, worker_id, claim_attempt, now))
            self.db.commit()
            return cur.rowcount == 1

    def get(self, job_id: str):
        with self.lock:
            row = self.db.execute("SELECT * FROM execution_jobs WHERE id=?", (job_id,)).fetchone()
            return dict(row) if row else None

    def list_by_task(self, task_id: str):
        """Return all execution records for one task, oldest first."""
        if not task_id:
            raise ValueError("task_id is required")
        with self.lock:
            rows = self.db.execute(
                "SELECT * FROM execution_jobs WHERE task_id=? ORDER BY created_at,id",
                (str(task_id),),
            )
            return [dict(row) for row in rows]


    def list(self, state: str | None = None):
        with self.lock:
            if state:
                rows = self.db.execute("SELECT * FROM execution_jobs WHERE state=? ORDER BY created_at", (state,))
            else:
                rows = self.db.execute("SELECT * FROM execution_jobs ORDER BY created_at")
            return [dict(row) for row in rows]
