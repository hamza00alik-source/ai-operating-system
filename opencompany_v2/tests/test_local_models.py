import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from opencompany.local_models import LocalModelError, LocalModelRuntime


class LocalModelRuntimeTests(unittest.TestCase):
    def test_readiness_is_local_and_does_not_make_network_calls(self):
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder) / "model.gguf"
            model.write_bytes(b"test")
            runtime = LocalModelRuntime(model, executable="llama-cli")
            with patch("opencompany.local_models.shutil.which", return_value="/usr/bin/llama-cli"):
                status = runtime.readiness()
            self.assertTrue(status["ready"])
            self.assertFalse(status["network_required_for_inference"])
            self.assertEqual(status["inference_mode"], "local-process")

    def test_missing_model_fails_before_process_start(self):
        runtime = LocalModelRuntime("/does/not/exist/model.gguf")
        with patch("opencompany.local_models.subprocess.run") as run:
            with self.assertRaises(LocalModelError):
                runtime.generate("hello")
            run.assert_not_called()

    def test_generation_uses_local_executable_and_model_file(self):
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder) / "model.gguf"
            model.write_bytes(b"test")
            completed = Mock(returncode=0, stdout="local answer", stderr="")
            with patch("opencompany.local_models.shutil.which", return_value="/usr/bin/llama-cli"):
                with patch("opencompany.local_models.subprocess.run", return_value=completed) as run:
                    result = LocalModelRuntime(model).generate("Say hello", max_tokens=32)
            self.assertEqual(result.text, "local answer")
            command = run.call_args.args[0]
            self.assertIn("-m", command)
            self.assertIn(str(model.resolve()), command)
            self.assertNotIn("https://", " ".join(command))
            self.assertFalse(run.call_args.kwargs["check"])

    def test_rejects_unsafe_generation_limits(self):
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder) / "model.gguf"
            model.write_bytes(b"test")
            runtime = LocalModelRuntime(model)
            with self.assertRaises(ValueError):
                runtime.generate("hello", max_tokens=0)
            with self.assertRaises(ValueError):
                runtime.generate("hello", max_tokens=5000)



    def test_hash_mismatch_blocks_model_execution(self):
        import hashlib
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder) / "model.gguf"
            model.write_bytes(b"approved-model")
            wrong_hash = hashlib.sha256(b"different-model").hexdigest()
            runtime = LocalModelRuntime(model, expected_sha256=wrong_hash)
            with patch("opencompany.local_models.subprocess.run") as run:
                with self.assertRaisesRegex(LocalModelError, "SHA-256"):
                    runtime.generate("hello")
                run.assert_not_called()

if __name__ == "__main__":
    unittest.main()
