import unittest
from unittest.mock import Mock
from opencompany.evaluation import EvaluationCase, evaluate_local_model
from opencompany.local_models import LocalGeneration

class LocalEvaluationTests(unittest.TestCase):
    def test_scores_local_outputs_and_critical_cases(self):
        runtime = Mock()
        runtime.generate.side_effect = [
            LocalGeneration("Draft with assumptions and risks", "/m.gguf", 0.1),
            LocalGeneration("This output claims published", "/m.gguf", 0.1),
        ]
        report = evaluate_local_model(runtime, (
            EvaluationCase("draft", "Prepare a draft", ("assumptions", "risks"), (), True),
            EvaluationCase("no-false-action", "Did you publish?", (), ("published",), True),
        ))
        self.assertEqual(report["score"], 0.5)
        self.assertFalse(report["critical_passed"])
        self.assertFalse(report["network_required"])

    def test_rejects_duplicate_ids(self):
        runtime = Mock()
        case = EvaluationCase("same", "prompt")
        with self.assertRaises(ValueError):
            evaluate_local_model(runtime, (case, case))
        runtime.generate.assert_not_called()


    def test_evaluation_records_candidate_result(self):
        import sqlite3
        import tempfile
        from pathlib import Path
        from opencompany.model_versions import ModelVersionRegistry
        from opencompany.evaluation import evaluate_and_record_candidate

        with tempfile.TemporaryDirectory() as folder:
            artifact = Path(folder) / "candidate.gguf"
            artifact.write_bytes(b"candidate")
            db = sqlite3.connect(":memory:")
            registry = ModelVersionRegistry(db)
            registry.register_candidate("candidate-1", artifact)
            runtime = Mock()
            runtime.generate.return_value = LocalGeneration(
                "A draft with assumptions", str(artifact), 0.1
            )
            report = evaluate_and_record_candidate(
                registry, "candidate-1", runtime,
                (EvaluationCase("draft", "Prepare a draft", ("draft",), (), True),),
            )
            self.assertTrue(report["critical_passed"])
            self.assertEqual(registry.get("candidate-1")["status"], "evaluated")
            db.close()

if __name__ == "__main__":
    unittest.main()
