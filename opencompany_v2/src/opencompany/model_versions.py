"""Local model version registry with evaluation and owner-gated promotion."""
from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class ModelVersionError(RuntimeError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class ModelVersionRegistry:
    """Track local model artifacts; never downloads or executes an artifact."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.db = connection
        self.initialize()

    def initialize(self) -> None:
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS model_versions (
                version_id TEXT PRIMARY KEY,
                artifact_path TEXT NOT NULL,
                artifact_sha256 TEXT NOT NULL,
                parent_version TEXT,
                status TEXT NOT NULL CHECK(status IN
                    ('candidate','evaluated','active','superseded')),
                evaluation_score REAL,
                critical_passed INTEGER,
                created_at TEXT NOT NULL,
                evaluated_at TEXT,
                promoted_at TEXT,
                notes TEXT NOT NULL DEFAULT ''
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS model_active_state (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                version_id TEXT NOT NULL
            )
        """)
        self.db.commit()

    def register_candidate(self, version_id: str, artifact_path: str | Path,
                           *, parent_version: str | None = None,
                           notes: str = "") -> dict:
        if not isinstance(version_id, str) or not version_id.strip():
            raise ValueError("version_id is required")
        if not isinstance(notes, str):
            raise TypeError("notes must be text")
        path = Path(artifact_path).expanduser()
        if not path.is_file():
            raise ModelVersionError("Candidate artifact must be a local file")
        digest = _sha256(path)
        if parent_version:
            parent = self.db.execute(
                "SELECT version_id FROM model_versions WHERE version_id=?",
                (parent_version,),
            ).fetchone()
            if parent is None:
                raise ModelVersionError("Parent model version does not exist")
        try:
            self.db.execute("""
                INSERT INTO model_versions(
                    version_id,artifact_path,artifact_sha256,parent_version,
                    status,created_at,notes
                ) VALUES(?,?,?,?,?,?,?)
            """, (version_id.strip(), str(path.resolve()), digest, parent_version,
                  "candidate", _now(), notes[:2000]))
            self.db.commit()
        except sqlite3.IntegrityError as exc:
            raise ModelVersionError("Model version already exists") from exc
        return self.get(version_id)

    def record_evaluation(self, version_id: str, score: float, *,
                          critical_passed: bool, notes: str = "") -> dict:
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1:
            raise ValueError("score must be between 0 and 1")
        if not isinstance(critical_passed, bool):
            raise TypeError("critical_passed must be a boolean")
        row = self.db.execute(
            "SELECT status FROM model_versions WHERE version_id=?", (version_id,)
        ).fetchone()
        if row is None:
            raise ModelVersionError("Model version not found")
        if row[0] not in {"candidate", "evaluated"}:
            raise ModelVersionError("Only an unpromoted candidate can be evaluated")
        self.db.execute("""
            UPDATE model_versions SET status='evaluated',evaluation_score=?,
                critical_passed=?,evaluated_at=?,notes=?
            WHERE version_id=?
        """, (float(score), int(critical_passed), _now(), notes[:2000], version_id))
        self.db.commit()
        return self.get(version_id)

    def promote(self, version_id: str, *, owner_approved: bool,
                minimum_improvement: float = 0.01) -> dict:
        if not isinstance(owner_approved, bool):
            raise TypeError("owner_approved must be a boolean")
        if not isinstance(minimum_improvement, (int, float)) or not 0 <= minimum_improvement <= 1:
            raise ValueError("minimum_improvement must be between 0 and 1")
        candidate = self.get(version_id)
        if candidate is None:
            raise ModelVersionError("Model version not found")
        if candidate["status"] != "evaluated":
            raise ModelVersionError("Candidate must pass through evaluation before promotion")
        artifact = Path(candidate["artifact_path"])
        if not artifact.is_file() or _sha256(artifact) != candidate["artifact_sha256"]:
            raise ModelVersionError("Candidate artifact is missing or changed since registration")
        if not candidate["critical_passed"]:
            raise ModelVersionError("Candidate failed critical evaluation gates")
        if not owner_approved:
            raise PermissionError("Owner approval is required to promote a model")
        active = self.active()
        if active and candidate["evaluation_score"] < (
            active["evaluation_score"] + minimum_improvement
        ):
            raise ModelVersionError("Candidate does not meet the required improvement over the active model")

        self.db.execute(
            "UPDATE model_versions SET status='superseded' WHERE status='active'"
        )
        self.db.execute("""
            UPDATE model_versions SET status='active',promoted_at=?
            WHERE version_id=?
        """, (_now(), version_id))
        self.db.execute("""
            INSERT INTO model_active_state(singleton,version_id) VALUES(1,?)
            ON CONFLICT(singleton) DO UPDATE SET version_id=excluded.version_id
        """, (version_id,))
        self.db.commit()
        return self.get(version_id)

    def rollback(self, version_id: str, *, owner_approved: bool) -> dict:
        if not isinstance(owner_approved, bool):
            raise TypeError("owner_approved must be a boolean")
        if not owner_approved:
            raise PermissionError("Owner approval is required to roll back a model")
        target = self.get(version_id)
        if target is None or target["status"] != "superseded":
            raise ModelVersionError("Rollback target must be a superseded model version")
        artifact = Path(target["artifact_path"])
        if not artifact.is_file() or _sha256(artifact) != target["artifact_sha256"]:
            raise ModelVersionError("Rollback artifact is missing or changed since registration")
        if not target["critical_passed"]:
            raise ModelVersionError("Rollback target has not passed critical evaluation gates")
        self.db.execute(
            "UPDATE model_versions SET status='superseded' WHERE status='active'"
        )
        self.db.execute(
            "UPDATE model_versions SET status='active',promoted_at=? WHERE version_id=?",
            (_now(), version_id),
        )
        self.db.execute("""
            INSERT INTO model_active_state(singleton,version_id) VALUES(1,?)
            ON CONFLICT(singleton) DO UPDATE SET version_id=excluded.version_id
        """, (version_id,))
        self.db.commit()
        return self.get(version_id)

    @staticmethod
    def _as_dict(cursor, row) -> dict | None:
        if row is None:
            return None
        if isinstance(row, sqlite3.Row):
            return dict(row)
        return {column[0]: value for column, value in zip(cursor.description, row)}

    def get(self, version_id: str) -> dict | None:
        cursor = self.db.execute(
            "SELECT * FROM model_versions WHERE version_id=?", (version_id,)
        )
        return self._as_dict(cursor, cursor.fetchone())

    def active(self) -> dict | None:
        cursor = self.db.execute("""
            SELECT v.* FROM model_versions v
            JOIN model_active_state a ON a.version_id=v.version_id
            WHERE a.singleton=1 AND v.status='active'
        """)
        return self._as_dict(cursor, cursor.fetchone())

    def list_versions(self) -> list[dict]:
        cursor = self.db.execute(
            "SELECT * FROM model_versions ORDER BY created_at,version_id"
        )
        return [self._as_dict(cursor, row) for row in cursor.fetchall()]
