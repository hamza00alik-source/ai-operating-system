# OpenCompany local model assets

Model files are intentionally not committed to this repository.

## First model

**SmolLM2-360M-Instruct-GGUF**

- Source: https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF
- Declared model licence: Apache-2.0 (verify the exact card and file before redistribution).
- Official GGUF file listed by the model repository: `smollm2-360m-instruct-q8_0.gguf` (about 386 MB).
- Intended use: local inference bootstrap and runtime integration tests.
- Limitation: small model; do not rely on it for unsupervised financial, legal, security, or customer commitments.

Download the model file using a normal browser or an approved local download tool, then place it under your external OpenCompany data directory. Keep the upstream model card and licence alongside it.

## Source code runtime

- https://github.com/ggml-org/llama.cpp
- MIT licence.
- Build the CLI locally for each target platform.
- OpenCompany calls `llama-cli` directly; it does not require a local HTTP inference server.

## Candidate for comparison

- Qwen3 0.6B: https://github.com/QwenLM
- Verify the exact checkpoint and any conversion repository before use.

## Do not commit

- GGUF or Safetensors weights.
- Training corpora or customer data.
- Private keys, access tokens or passwords.
