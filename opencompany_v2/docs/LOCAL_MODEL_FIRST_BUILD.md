# Local-model-first OpenCompany build

Status: first implementation stage. This document defines the no-remote-inference direction for the OpenCompany clean rebuild.

## Non-negotiable runtime rule

OpenCompany agent reasoning must execute against model files stored on the user's own device or a device they control. No hosted LLM inference APIs, API keys, provider routers, or silent remote fallbacks are part of this build.

Downloading source code, model weights, tokenizer files, datasets, and release assets is a separate setup activity. After the artifacts are installed, inference is local and can run offline. GitHub is used as source control and research, not as an inference provider.

## Initial open-source stack

| Component | Selected project | Licence / reason |
|---|---|---|
| First local bootstrap model | HuggingFaceTB/SmolLM2-360M-Instruct-GGUF | Model card identifies Apache-2.0; compact GGUF |
| Local inference source | ggml-org/llama.cpp | MIT; C/C++ inference runtime |
| Open training research | allenai/OLMo | Apache-2.0 code; published model/training artifacts |
| Independent training prototype | opencompany_v2/training/train_char_transformer.py | First-party code; random initialization; local corpus only |

Model licence and code licence are distinct. Preserve upstream notices, inspect each exact checkpoint's model card and licence before commercial distribution, and record the source revision and file hash for every downloaded artifact.

## Model roles and limitations

### Bootstrap model: SmolLM2 360M Instruct

Source: https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF

The official GGUF repository lists an approximately 386 MB Q8_0 artifact and Apache-2.0 licence. It is selected for initial local-runtime integration and constrained-device testing, not because it is sufficiently capable to autonomously operate a company by itself.

### Larger comparison candidate: Qwen3 0.6B

Source: https://github.com/QwenLM

Evaluate the exact 0.6B checkpoint, tokenizer, GGUF conversion provenance, and licence before adding it to the approved catalogue. Do not assume every checkpoint in a model family has identical terms.

### Training research: OLMo

Source: https://github.com/allenai/OLMo

OLMo is useful because its project publishes training, evaluation and inference code and documents checkpoints and training data. The released OLMo-1B HF checkpoint is several gigabytes; it is a research/reference candidate, not the initial phone model.

## Device storage layout

Keep model artifacts outside Git history:

```text
opencompany-data/
  models/
    registry.json
    weights/
      smollm2-360m-instruct-q8_0.gguf
    licenses/
      smollm2-model-card.txt
  training/
    corpora/
    experiments/
    checkpoints/
```

Do not commit model weights, private corpora, customer records, API keys, or generated business secrets.

## Build llama.cpp from source

Use the official upstream source and build instructions: https://github.com/ggml-org/llama.cpp

The local CLI must be available as `llama-cli` (or an explicit executable path). Build it on the target platform; Windows and Android/Termux need platform-specific compiler/toolchain setup. The runtime invokes the executable directly as a child process and does not start an HTTP server.

Example local invocation after the model file is manually downloaded:

```bash
llama-cli -m /absolute/path/to/smollm2-360m-instruct-q8_0.gguf -p "Summarize this task" -n 160 -c 2048 --no-display-prompt --simple-io
```

OpenCompany uses the same local process interface in `opencompany.local_models.LocalModelRuntime`.

## Independent model creation

The first-party training prototype initializes a tiny causal Transformer from random weights and trains it only on a local UTF-8 text corpus:

```bash
cd opencompany_v2
pip install -e ".[training]"
python training/train_char_transformer.py --data /path/to/approved-corpus.txt --steps 1000
```

This is a proof that OpenCompany can own a training loop and produce its own checkpoint. A character-level prototype is not a competitive business assistant. The next stages are a subword tokenizer, data provenance/rights checks, reproducible train/validation/test splits, better architectures, instruction tuning, benchmark gates, and a compatible inference/export path.


## Controlled self-improvement and model versioning

OpenCompany now includes a local SQLite model-version registry and an offline evaluation harness:

- `opencompany.model_versions.ModelVersionRegistry` records local artifact paths, SHA-256 hashes, parent versions, evaluation outcomes, and active/superseded state.
- `opencompany.evaluation.evaluate_local_model` runs fixed prompts through a local runtime and checks required/forbidden terms.
- A candidate must pass critical checks, exceed the active model's score by the configured margin, and receive explicit owner approval before promotion.
- Rollback to a previously validated version also requires owner approval.

The starter evaluator uses exact-term regression checks only. It is not a semantic benchmark. A serious self-improvement system must later add task-specific held-out datasets, human review, adversarial tests, calibration, reproducibility, and performance/resource measurements. A model cannot approve its own promotion.

## Self-improvement safety

The AI may propose changes to its prompts, skills, training data, model weights, architecture, or code. Every candidate version must be evaluated against a fixed regression suite and held-out tests. Preserve the previous known-good version and support rollback. It must not rewrite its active runtime, remove its own permission checks, or deploy untested changes autonomously.

## Company execution boundaries

Local model inference does not itself grant authority to send messages, publish content, spend money, sign agreements, change account credentials, or access arbitrary files. Those actions remain separate capabilities with owner approvals and auditable records.

## Acceptance criteria for this stage

- No external inference API is needed for a model response.
- The model file and inference executable are verified as local files.
- Runtime uses subprocess arguments, never shell-string execution.
- Missing model/runtime fails closed with a useful message.
- The experimental training script uses only a local corpus and writes a checkpoint/report.
- No model weights or training corpus are committed to Git.
