"""Train a tiny causal character Transformer from scratch on a local text file.

This is a research bootstrap, not a production-quality general-purpose LLM.
It requires the optional PyTorch training extra and never downloads data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="Path to a local UTF-8 .txt corpus")
    parser.add_argument("--output", default="artifacts/tiny-char-model")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--sequence-length", type=int, default=128)
    parser.add_argument("--width", type=int, default=128)
    parser.add_argument("--layers", type=int, default=4)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    args = parser.parse_args()

    try:
        import torch
        from torch import nn
        import torch.nn.functional as F
    except ImportError as exc:
        raise SystemExit("Install the optional training dependencies: pip install -e '.[training]'") from exc

    source = Path(args.data).expanduser()
    if not source.is_file():
        raise SystemExit(f"Local training corpus not found: {source}")
    raw = source.read_bytes()
    text = raw.decode("utf-8")
    if len(text) < args.sequence_length * 4:
        raise SystemExit("Corpus is too small for the selected sequence length.")
    if args.steps < 1 or args.batch_size < 1 or args.sequence_length < 8:
        raise SystemExit("Training steps, batch size and sequence length must be positive.")
    if args.width % args.heads:
        raise SystemExit("Model width must be divisible by attention heads.")

    chars = sorted(set(text))
    stoi = {char: index for index, char in enumerate(chars)}
    encoded = torch.tensor([stoi[char] for char in text], dtype=torch.long)
    split = max(args.sequence_length + 2, int(len(encoded) * 0.9))
    train_data = encoded[:split]
    validation_data = encoded[split:] if len(encoded) - split > args.sequence_length + 1 else encoded[:]

    class TinyCausalTransformer(nn.Module):
        def __init__(self):
            super().__init__()
            self.token = nn.Embedding(len(chars), args.width)
            self.position = nn.Embedding(args.sequence_length, args.width)
            layer = nn.TransformerEncoderLayer(
                d_model=args.width,
                nhead=args.heads,
                dim_feedforward=args.width * 4,
                dropout=0.1,
                activation="gelu",
                batch_first=True,
                norm_first=True,
            )
            self.blocks = nn.TransformerEncoder(layer, num_layers=args.layers)
            self.norm = nn.LayerNorm(args.width)
            self.output = nn.Linear(args.width, len(chars), bias=False)
            self.output.weight = self.token.weight
            self.register_buffer(
                "causal_mask",
                torch.triu(torch.ones(args.sequence_length, args.sequence_length, dtype=torch.bool), diagonal=1),
            )

        def forward(self, tokens, targets=None):
            positions = torch.arange(tokens.shape[1], device=tokens.device)
            x = self.token(tokens) + self.position(positions)[None, :, :]
            x = self.blocks(x, mask=self.causal_mask[:tokens.shape[1], :tokens.shape[1]])
            logits = self.output(self.norm(x))
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1)) if targets is not None else None
            return logits, loss

    torch.manual_seed(42)
    model = TinyCausalTransformer()
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)

    def batch(data):
        starts = torch.randint(0, len(data) - args.sequence_length - 1, (args.batch_size,))
        x = torch.stack([data[i:i + args.sequence_length] for i in starts])
        y = torch.stack([data[i + 1:i + args.sequence_length + 1] for i in starts])
        return x, y

    def evaluate(data):
        model.eval()
        with torch.no_grad():
            x, y = batch(data)
            _, loss = model(x, y)
        model.train()
        return float(loss)

    model.train()
    for step in range(1, args.steps + 1):
        x, y = batch(train_data)
        _, loss = model(x, y)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step == 1 or step % max(1, args.steps // 10) == 0 or step == args.steps:
            print(f"step={step} train_loss={loss.item():.4f} validation_loss={evaluate(validation_data):.4f}")

    destination = Path(args.output)
    destination.mkdir(parents=True, exist_ok=True)
    checkpoint = destination / "checkpoint.pt"
    torch.save({
        "state_dict": model.state_dict(),
        "vocabulary": chars,
        "config": {
            "width": args.width, "layers": args.layers, "heads": args.heads,
            "sequence_length": args.sequence_length, "architecture": "tiny-char-transformer-v0",
        },
    }, checkpoint)
    report = {
        "status": "trained",
        "architecture": "tiny-char-transformer-v0",
        "training_steps": args.steps,
        "parameters": sum(parameter.numel() for parameter in model.parameters()),
        "vocabulary_size": len(chars),
        "corpus_characters": len(text),
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "checkpoint": checkpoint.name,
        "data_source": "local-file-only",
        "external_inference_api_used": False,
        "limitations": [
            "character-level tokenizer",
            "small experimental architecture",
            "not a production general-purpose assistant",
        ],
    }
    (destination / "training_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    (destination / "vocabulary.json").write_text(
        json.dumps(chars, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
