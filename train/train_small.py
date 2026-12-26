"""Shrink experiments: factorised embeddings and/or fewer layers, starting from pretrained weights.

The embedding table is 98M of mmBERT-small's 140M parameters, spent on 256k tokens so that every
language works. Factorising it (ALBERT's trick) keeps all those tokens but stores them in `rank`
dimensions and projects up, which is the only way to get small without dropping languages.
"""
import argparse, json, os, time
import torch, torch.nn as nn, torch.nn.functional as F
from torch.utils.data import DataLoader
from transformers import AutoTokenizer

import train
from train import Examples
from train_pretrained import PretrainedDecisionModel, collate
from evaluate import report


class FactorisedEmbedding(nn.Module):
    """256k x rank lookup followed by a projection up to the model width."""

    def __init__(self, pretrained: nn.Embedding, rank: int):
        super().__init__()
        vocab, width = pretrained.weight.shape
        self.table = nn.Embedding(vocab, rank)
        self.projection = nn.Linear(rank, width, bias=False)
        with torch.no_grad():
            weights = pretrained.weight.detach().float()
            centre = weights.mean(0, keepdim=True)
            centred = weights - centre
            # Randomised SVD: exact on 256k x 384 is slow and pointless for an initialisation.
            probe = torch.randn(centred.size(1), min(rank * 2, centred.size(1)), device=centred.device)
            basis, _ = torch.linalg.qr(centred @ probe)
            left, values, right = torch.linalg.svd(basis.T @ centred, full_matrices=False)
            self.table.weight.copy_((basis @ left[:, :rank]) * values[:rank])
            self.projection.weight.copy_(right[:rank].T)
        self.register_buffer("centre", centre)

    def forward(self, input_ids):
        return self.projection(self.table(input_ids)) + self.centre


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--encoder", default="jhu-clsp/mmBERT-small")
    parser.add_argument("--factorise", type=int, default=0, help="embedding rank, 0 to leave alone")
    parser.add_argument("--layers", type=int, default=0, help="keep this many evenly spaced layers, 0 for all")
    parser.add_argument("--pool", default="../data/train.jsonl")
    parser.add_argument("--eval", default="../data/eval.jsonl")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--lr", type=float, default=8e-5)
    parser.add_argument("--out", required=True)
    parser.add_argument("--length", type=int, default=0,
                        help="sequence length; the gate needs far less than the skill model")
    parser.add_argument("--head-length", type=int, default=0,
                        help="how much of that the question and options may use")
    args = parser.parse_args()

    device = "cuda"
    if args.length:
        # Two short options need nothing like the budget fifteen do, and a shorter sequence is a
        # faster model. Examples reads these when it builds each row.
        train.MAX_LEN = args.length
        train.HEAD_MAX_LEN = args.head_length or args.length // 2
    tokenizer = AutoTokenizer.from_pretrained(args.encoder)
    pad = tokenizer.pad_token_id or 0
    train_loader = DataLoader(Examples(args.pool, tokenizer), args.batch, shuffle=True,
                              num_workers=4, collate_fn=lambda b: collate(b, pad))
    eval_rows = [json.loads(line) for line in open(args.eval, encoding="utf-8")]
    eval_loader = DataLoader(Examples(args.eval, tokenizer), args.batch, num_workers=2,
                             collate_fn=lambda b: collate(b, pad))

    model = PretrainedDecisionModel(args.encoder)
    if args.layers:
        # Keep evenly spaced layers, including the first and last: the usual recipe for depth
        # pruning a pretrained encoder before fine-tuning it back up.
        existing = model.encoder.layers
        keep = [round(i * (len(existing) - 1) / (args.layers - 1)) for i in range(args.layers)]
        model.encoder.layers = nn.ModuleList([existing[i] for i in keep])
        model.encoder.config.num_hidden_layers = args.layers
        print("kept layers", keep, flush=True)
    if args.factorise:
        embeddings = model.encoder.embeddings
        embeddings.tok_embeddings = FactorisedEmbedding(embeddings.tok_embeddings, args.factorise)
    model.to(device)
    total = sum(p.numel() for p in model.parameters())
    print(f"CONFIG {args.encoder} layers={args.layers or 'all'} factorise={args.factorise} parameters {total/1e6:.1f} M "
          f"(int8 about {total/1e6:.0f} MB)", flush=True)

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
            if step % 500 == 0:
                print(f"  step {step}/{steps} loss {loss.item():.3f}", flush=True)

    model.eval()
    guesses = []
    with torch.no_grad():
        for input_ids, attention, marker_pos, marker_mask, labels in eval_loader:
            logits = model(input_ids.to(device), attention.to(device), marker_pos.to(device), marker_mask.to(device))
            guesses.extend(logits.argmax(-1).cpu().tolist())
    named = [list(row["options"])[min(g, len(row["options"]) - 1)] for row, g in zip(eval_rows, guesses)]
    report(f"{args.encoder} layers={args.layers or 'all'} factorise={args.factorise} ({total/1e6:.0f}M)", eval_rows, named, 0.0)

    os.makedirs(args.out, exist_ok=True)
    torch.save({"state_dict": model.state_dict(), "encoder": args.encoder, "factorise": args.factorise,
                "layers": args.layers, "length": train.MAX_LEN, "head_length": train.HEAD_MAX_LEN},
               args.out + "/model.pt")
    tokenizer.save_pretrained(args.out)
    print("saved", args.out, flush=True)
