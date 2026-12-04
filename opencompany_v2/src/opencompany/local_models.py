"""Offline model inference through a local llama.cpp executable.

This module deliberately has no HTTP client, provider SDK, API key, or remote
inference fallback. Model weights and the inference executable must exist locally.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


class LocalModelError(RuntimeError):
    """A local model could not be loaded or executed."""


@dataclass(frozen=True)
class LocalGeneration:
    text: str
    model_path: str
    elapsed_seconds: float


class LocalModelRuntime:
    """Run a GGUF model as a child process; never contacts a model service."""

    def __init__(
        self,
        model_path: str | Path,
        *,
        executable: str = "llama-cli",
        context_tokens: int = 2048,
        timeout_seconds: int = 180,
        expected_sha256: str | None = None,
    ) -> None:
        self.model_path = Path(model_path).expanduser()
        self.executable = executable
        if not isinstance(context_tokens, int) or isinstance(context_tokens, bool):
            raise ValueError("context_tokens must be an integer")
        if not 128 <= context_tokens <= 131072:
            raise ValueError("context_tokens must be between 128 and 131072")
        if not isinstance(timeout_seconds, int) or isinstance(timeout_seconds, bool):
            raise ValueError("timeout_seconds must be an integer")
        if not 1 <= timeout_seconds <= 3600:
            raise ValueError("timeout_seconds must be between 1 and 3600")
        if expected_sha256 is not None and (
            not isinstance(expected_sha256, str)
            or len(expected_sha256) != 64
            or any(char not in "0123456789abcdefABCDEF" for char in expected_sha256)
        ):
            raise ValueError("expected_sha256 must be a 64-character hexadecimal digest")
        self.context_tokens = context_tokens
        self.timeout_seconds = timeout_seconds
        self.expected_sha256 = expected_sha256.lower() if expected_sha256 else None

    def _verify_model_hash(self) -> None:
        if self.expected_sha256 is None:
            return
        digest = hashlib.sha256()
        with self.model_path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != self.expected_sha256:
            raise LocalModelError("Local model SHA-256 does not match the approved model record")

    def readiness(self) -> dict[str, object]:
        """Report local prerequisites without network access."""
        executable = shutil.which(self.executable)
        return {
            "ready": bool(executable and self.model_path.is_file()),
            "executable_found": bool(executable),
            "model_found": self.model_path.is_file(),
            "model_path": str(self.model_path),
            "inference_mode": "local-process",
            "network_required_for_inference": False,
            "integrity_check_configured": self.expected_sha256 is not None,
        }

    def generate(self, prompt: str, *, max_tokens: int = 256) -> LocalGeneration:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be non-empty text")
        if len(prompt) > 100_000:
            raise ValueError("prompt exceeds the 100,000-character safety limit")
        if not isinstance(max_tokens, int) or isinstance(max_tokens, bool):
            raise ValueError("max_tokens must be an integer")
        if not 1 <= max_tokens <= 4096:
            raise ValueError("max_tokens must be between 1 and 4096")
        if not self.model_path.is_file():
            raise LocalModelError(f"Local model file not found: {self.model_path}")
        self._verify_model_hash()
        executable = shutil.which(self.executable)
        if not executable:
            raise LocalModelError(
                f"Local inference executable not found: {self.executable}. "
                "Build llama.cpp from source and install llama-cli."
            )

        command = [
            executable,
            "-m", str(self.model_path.resolve()),
            "-p", prompt,
            "-n", str(max_tokens),
            "-c", str(self.context_tokens),
            "--no-display-prompt",
            "--simple-io",
        ]
        started = time.monotonic()
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise LocalModelError("Local model generation timed out") from exc
        except OSError as exc:
            raise LocalModelError(f"Could not start local inference: {exc}") from exc

        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "").strip()[-1200:]
            raise LocalModelError(
                f"Local inference exited with status {completed.returncode}: {detail}"
            )
        output = (completed.stdout or "").strip()
        if not output:
            raise LocalModelError("Local model returned empty output")
        return LocalGeneration(
            text=output,
            model_path=str(self.model_path.resolve()),
            elapsed_seconds=round(time.monotonic() - started, 3),
        )
