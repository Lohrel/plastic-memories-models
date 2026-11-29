"""Train the student decision model on the option-matching pool.

Sequences are built with Laya's own `build_sequence`, so the student learns the exact format the
Java side will send, and the two models stay interchangeable.
"""
import argparse
import json
import random
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

from model import StudentDecisionModel, init_embeddings_from_teacher

MAX_LEN = 320
# Leave room for the utterance: the header (instructions plus every option text) must not be able
# to eat the whole budget, or build_sequence silently truncates the state or drops option markers.
# Sized for every skill the mod can run at once: sixteen options of roughly a dozen tokens each.
HEAD_MAX_LEN = 220
MAX_OPTIONS = 16


class Examples(Dataset):
    def __init__(self, path, tokenizer, limit=None):
        self.rows = []
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                self.rows.append(json.loads(line))
                if limit and len(self.rows) >= limit:
                    break
        self.tokenizer = tokenizer

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        from laya.common import build_sequence

        row = self.rows[index]
        names = list(row["options"])
        question = {"t": "choice", "ins": "What is the player asking for?",
                    "crit": {name: row["options"][name] for name in names}}
        ids, markers = build_sequence(self.tokenizer, row["text"], question,
                                      max_len=MAX_LEN, head_max_len=HEAD_MAX_LEN)
        assert len(markers) == len(names), "an option marker was truncated away"
        return {"ids": ids, "markers": markers, "label": names.index(row["label"]),
                "locale": row["locale"], "options": len(names)}


def collate(batch, pad_id):
    width = max(len(item["ids"]) for item in batch)
    options = max(item["options"] for item in batch)
    input_ids = torch.full((len(batch), width), pad_id, dtype=torch.long)
    attention = torch.zeros((len(batch), width), dtype=torch.long)
    marker_pos = torch.zeros((len(batch), options), dtype=torch.long)
    marker_mask = torch.zeros((len(batch), options), dtype=torch.bool)
    labels = torch.tensor([item["label"] for item in batch], dtype=torch.long)
    for row, item in enumerate(batch):
        ids = item["ids"]
        input_ids[row, :len(ids)] = torch.tensor(ids)
        attention[row, :len(ids)] = 1
        markers = item["markers"][:options]
        marker_pos[row, :len(markers)] = torch.tensor(markers)
        marker_mask[row, :len(markers)] = True
    return input_ids, attention, marker_pos, marker_mask, labels


def accuracy(model, loader, device):
    """Rough progress signal only. The honest number comes from evaluate.py on the held-out file."""
    model.eval()
    correct = total = 0
    with torch.no_grad():
        for input_ids, attention, marker_pos, marker_mask, labels in loader:
            logits = model(input_ids.to(device), attention.to(device), marker_pos.to(device), marker_mask.to(device))
            hits = (logits.argmax(-1).cpu() == labels)
            correct += int(hits.sum())
            total += len(labels)
    model.train()
    return correct / max(1, total)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pool", default="../data/pool.jsonl")
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--layers", type=int, default=6)
    parser.add_argument("--width", type=int, default=384)
    parser.add_argument("--embed", type=int, default=128)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--out", default="../checkpoints/student")
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    import laya
    teacher = laya.load("convaiinnovations/laya-multilingual")
    tokenizer = teacher.tok

    data = Examples(args.pool, tokenizer, args.limit)
    split = int(len(data) * 0.95)
    generator = torch.Generator().manual_seed(0)
    train_set, test_set = torch.utils.data.random_split(data, [split, len(data) - split], generator=generator)
    pad_id = tokenizer.pad_token_id or 0
    train_loader = DataLoader(train_set, args.batch, shuffle=True, num_workers=4,
                              collate_fn=lambda b: collate(b, pad_id))
    test_loader = DataLoader(test_set, args.batch, num_workers=2, collate_fn=lambda b: collate(b, pad_id))

    model = StudentDecisionModel(embed=args.embed, width=args.width, layers=args.layers,
                                 heads=max(1, args.width // 64), ffn=args.width * 3).to(device)
    print("student parameters", round(model.parameter_count() / 1e6, 1), "M", flush=True)
    init_embeddings_from_teacher(model, teacher.model.encoder.get_input_embeddings(), rank=args.embed)
    del teacher
    torch.cuda.empty_cache()

    optimiser = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    steps = args.epochs * len(train_loader)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, args.lr, total_steps=steps, pct_start=0.1)
    step = 0
    started = time.time()
    for epoch in range(args.epochs):
        for input_ids, attention, marker_pos, marker_mask, labels in train_loader:
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
                logits = model(input_ids.to(device), attention.to(device),
                               marker_pos.to(device), marker_mask.to(device))
                loss = F.cross_entropy(logits, labels.to(device))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimiser.step()
            schedule.step()
            optimiser.zero_grad(set_to_none=True)
            step += 1
            if step % 200 == 0:
                print(f"step {step}/{steps} loss {loss.item():.3f} "
                      f"{(time.time()-started)/step:.2f}s/step", flush=True)
        print(f"epoch {epoch+1} accuracy {accuracy(model, test_loader, device):.4f}", flush=True)

    Path(args.out).mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": model.state_dict(),
                "config": {"embed": args.embed, "width": args.width, "layers": args.layers}},
               Path(args.out) / "student.pt")
    print("saved to", args.out)


if __name__ == "__main__":
    main()
