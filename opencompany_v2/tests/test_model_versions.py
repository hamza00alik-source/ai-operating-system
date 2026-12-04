import sqlite3
import tempfile
import unittest
from pathlib import Path

from opencompany.model_versions import ModelVersionError, ModelVersionRegistry


class ModelVersionRegistryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.registry = ModelVersionRegistry(self.db)
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def artifact(self, name, content):
        path = self.root / name
        path.write_bytes(content)
        return path

    def test_candidate_requires_local_artifact_and_records_hash(self):
        with self.assertRaises(ModelVersionError):
            self.registry.register_candidate("missing", self.root / "missing.gguf")
        path = self.artifact("v1.gguf", b"model-one")
        record = self.registry.register_candidate("v1", path)
        self.assertEqual(record["status"], "candidate")
        self.assertEqual(len(record["artifact_sha256"]), 64)
        self.assertIsNone(self.registry.active())

    def test_promotion_requires_critical_pass_and_owner_approval(self):
        path = self.artifact("v1.gguf", b"model-one")
        self.registry.register_candidate("v1", path)
        self.registry.record_evaluation("v1", 0.8, critical_passed=True)
        with self.assertRaises(PermissionError):
            self.registry.promote("v1", owner_approved=False)
        active = self.registry.promote("v1", owner_approved=True)
        self.assertEqual(active["status"], "active")
        self.assertEqual(self.registry.active()["version_id"], "v1")

    def test_promotion_requires_improvement_and_rollback_is_owner_gated(self):
        first = self.artifact("v1.gguf", b"model-one")
        second = self.artifact("v2.gguf", b"model-two")
        self.registry.register_candidate("v1", first)
        self.registry.record_evaluation("v1", 0.8, critical_passed=True)
        self.registry.promote("v1", owner_approved=True)

        self.registry.register_candidate("v2", second, parent_version="v1")
        self.registry.record_evaluation("v2", 0.79, critical_passed=True)
        with self.assertRaises(ModelVersionError):
            self.registry.promote("v2", owner_approved=True)
        self.registry.record_evaluation("v2", 0.85, critical_passed=True)
        self.registry.promote("v2", owner_approved=True)
        self.assertEqual(self.registry.active()["version_id"], "v2")
        with self.assertRaises(PermissionError):
            self.registry.rollback("v1", owner_approved=False)
        self.registry.rollback("v1", owner_approved=True)
        self.assertEqual(self.registry.active()["version_id"], "v1")

    def test_failed_critical_gate_cannot_be_promoted(self):
        path = self.artifact("bad.gguf", b"bad")
        self.registry.register_candidate("bad", path)
        self.registry.record_evaluation("bad", 0.99, critical_passed=False)
        with self.assertRaises(ModelVersionError):
            self.registry.promote("bad", owner_approved=True)

    def test_artifact_tampering_blocks_promotion(self):
        path = self.artifact("tamper.gguf", b"original")
        self.registry.register_candidate("tamper", path)
        self.registry.record_evaluation("tamper", 0.9, critical_passed=True)
        path.write_bytes(b"modified")
        with self.assertRaisesRegex(ModelVersionError, "changed since registration"):
            self.registry.promote("tamper", owner_approved=True)


if __name__ == "__main__":
    unittest.main()
