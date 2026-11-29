"""Fine-tune a pretrained small multilingual encoder with Laya's marker head.

The from-scratch student learned MASSIVE but not our skills: 42M parameters trained on 76k rows
cannot learn a language, only a task. This starts from an encoder that already knows 100+
languages and only teaches it the option-matching job.
"""
import argparse, json, time
import torch, torch.nn as nn, torch.nn.functional as F
from torch.utils.data import DataLoader
from transformers import AutoModel

from train import Examples, collate as base_collate


def collate(batch, pad_id, multiple=64):
    """Pad the batch width up to a multiple of 64 (see the note in PretrainedDecisionModel)."""
    input_ids, attention, marker_pos, marker_mask, labels = base_collate(batch, pad_id)
    width = input_ids.size(1)
    padded = (width + multiple - 1) // multiple * multiple
    if padded != width:
        import torch as _torch
        pad_ids = _torch.full((input_ids.size(0), padded - width), pad_id, dtype=input_ids.dtype)
        input_ids = _torch.cat([input_ids, pad_ids], 1)
        attention = _torch.cat([attention, _torch.zeros_like(pad_ids)], 1)
    return input_ids, attention, marker_pos, marker_mask, labels
from evaluate import report


class PretrainedDecisionModel(nn.Module):
    def __init__(self, name):
        super().__init__()
        # eager attention plus 64-aligned padding: ModernBERT's fused path hits a CUDA
        # misaligned-address crash on some sequence lengths.
        self.encoder = AutoModel.from_pretrained(name, attn_implementation="eager")
        width = self.encoder.config.hidden_size
        self.scorer = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, width), nn.GELU(), nn.Linear(width, 1))

    def forward(self, input_ids, attention_mask, marker_pos, marker_mask):
        hidden = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        gathered = torch.gather(hidden, 1, marker_pos.clamp(min=0).unsqueeze(-1).expand(-1, -1, hidden.size(-1)))
        logits = self.scorer(gathered).squeeze(-1).float()
        return logits.masked_fill(~marker_mask.bool(), -1e4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--encoder", default="jhu-clsp/mmBERT-small")
    parser.add_argument("--pool", default="../data/train.jsonl")
    parser.add_argument("--eval", default="../data/eval.jsonl")
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--lr", type=float, default=5e-5)
    parser.add_argument("--out", default="../checkpoints/student-pretrained")
    args = parser.parse_args()

    device = "cuda"
    import laya
    tokenizer = laya.load("convaiinnovations/laya-multilingual").tok
    pad = tokenizer.pad_token_id or 0
    train_data = Examples(args.pool, tokenizer)
    eval_rows = [json.loads(line) for line in open(args.eval, encoding="utf-8")]
    eval_data = Examples(args.eval, tokenizer)
    train_loader = DataLoader(train_data, args.batch, shuffle=True, num_workers=4, collate_fn=lambda b: collate(b, pad))
    eval_loader = DataLoader(eval_data, args.batch, num_workers=2, collate_fn=lambda b: collate(b, pad))

    model = PretrainedDecisionModel(args.encoder).to(device)
    print("parameters", round(sum(p.numel() for p in model.parameters())/1e6, 1), "M", flush=True)
    optimiser = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    steps = args.epochs * len(train_loader)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, args.lr, total_steps=steps, pct_start=0.06)
    step, started = 0, time.time()
    for epoch in range(args.epochs):
        for input_ids, attention, marker_pos, marker_mask, labels in train_loader:
            with torch.autocast("cuda", dtype=torch.bfloat16):
                logits = model(input_ids.to(device), attention.to(device), marker_pos.to(device), marker_mask.to(device))
                loss = F.cross_entropy(logits, labels.to(device))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimiser.step(); schedule.step(); optimiser.zero_grad(set_to_none=True)
            step += 1
            if step % 300 == 0:
                print(f"step {step}/{steps} loss {loss.item():.3f} {(time.time()-started)/step:.2f}s/step", flush=True)

    model.eval()
    guesses = []
    with torch.no_grad():
        for input_ids, attention, marker_pos, marker_mask, labels in eval_loader:
            logits = model(input_ids.to(device), attention.to(device), marker_pos.to(device), marker_mask.to(device))
            guesses.extend(logits.argmax(-1).cpu().tolist())
    named = [list(row["options"])[min(guess, len(row["options"]) - 1)] for row, guess in zip(eval_rows, guesses)]
    report(f"fine-tuned {args.encoder}", eval_rows, named, 0.0)
    import os
    os.makedirs(args.out, exist_ok=True)
    torch.save({"state_dict": model.state_dict(), "encoder": args.encoder}, args.out + "/model.pt")
    print("saved", args.out)
