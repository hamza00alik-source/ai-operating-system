# OpenCompany — Clean Rebuild

This directory contains a first-party implementation of OpenCompany. It does not import, copy, or depend on another AI-company repository.

## Principles
- Owner-owned architecture and source.
- Local-model-first: no hosted LLM inference APIs or remote inference fallback.
- Free-first operation; no paid resources by default.
- Evidence before opportunity claims.
- Autonomous execution only within explicit capability boundaries.
- Owner approval for publishing, spending, customer commitments, refunds, production changes, and sensitive operations.
- Research and task completion never count as revenue.
- Secrets and model weights stay outside the repository.

## Implemented foundation
- Domain entities, task lifecycle validation, and task service.
- SQLite persistence and append-only hash-linked event ledger.
- Transparent opportunity scoring.
- Fail-closed owner approval policy.
- Agent profile/result contracts and approval-gated persistent brain memories.
- Product draft/review workflow and channel-readiness checks.
- Durable SQLite execution queue with idempotent enqueue, worker leases, heartbeat, retries, and dead-letter state.
- Bounded worker dispatch through explicitly registered handlers.
- Read-only skill catalog and capability-based discovery.
- Local GGUF inference adapter that invokes a local llama.cpp executable directly; no HTTP inference server or external LLM API is required.
- Experimental from-scratch character Transformer training script using a local corpus only.
- Offline local-model regression evaluation and SQLite model-version registry with owner-gated promotion and rollback.

## Local model setup

See [docs/LOCAL_MODEL_FIRST_BUILD.md](docs/LOCAL_MODEL_FIRST_BUILD.md) and [models/README.md](models/README.md).

The initial model candidate is SmolLM2-360M-Instruct-GGUF (Apache-2.0 model card, approximately 386 MB Q8_0). Build llama.cpp from its MIT-licensed source and store the model file outside Git history. The first model is a bootstrap for local runtime integration, not the final company intelligence.

## Train an original experimental model

Requires the optional PyTorch extra:

```bash
pip install -e ".[training]"
python training/train_char_transformer.py --data /path/to/approved-corpus.txt --steps 1000
```

This creates a small random-initialized causal Transformer checkpoint. It demonstrates first-party training, but is not yet a production-quality general-purpose assistant.

## Run and test

Requires Python 3.11+.

```bash
cd opencompany_v2
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m opencompany
python -m unittest discover -s tests -v
```

## Execution semantics

The queue provides at-least-once delivery, not exactly-once side effects. Handlers must be idempotent and external side effects must pass the owner-approval policy. Local inference does not grant permission to publish, contact customers, spend money, or make commitments.

## Roadmap

1. Local model loading and model provenance.
2. Local CEO/specialist orchestration through the local runtime.
3. Durable business memory and learning from reviewed outcomes.
4. Revenue workflows with evidence-backed accounting and approval gates.
5. Controlled self-improvement with fixed evaluation suites, versioning and rollback.
6. Platform packaging for Windows and Android/Termux.
