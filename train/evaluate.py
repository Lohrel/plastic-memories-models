"""Compare the student, the Laya teacher, and a keyword baseline on held-out phrasings.

Reports accuracy by language and separately for our catalogue (the requests that matter in game)
and MASSIVE (general intents, a check that the multilingual ability survived).
"""
import argparse
import json
import re
import time
from collections import defaultdict

import torch

from model import StudentDecisionModel

STOP = {"the", "a", "an", "or", "and", "to", "for", "of", "them", "they", "player", "at", "in",
        "with", "is", "no", "being", "asked", "something", "their", "that", "it", "on", "up"}


def load_rows(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def keyword_guess(row):
    """The floor: match words shared between the utterance and each option's description."""
    words = set(re.findall(r"\w+", row["text"].lower()))
    best, best_score = None, 0
    for name, description in row["options"].items():
        overlap = len({w for w in re.findall(r"\w+", description.lower()) if w not in STOP} & words)
        if overlap > best_score:
            best, best_score = name, overlap
    # No overlap means no answer. Returning NONE here would score free hits on every non-English
    # row, since the descriptions are English; that flatters the baseline instead of measuring it.
    return best or "__abstain__"


def student_guesses(rows, checkpoint, tokenizer, device, batch=64):
    from laya.common import build_sequence

    blob = torch.load(checkpoint, map_location="cpu", weights_only=False)
    config = blob["config"]
    model = StudentDecisionModel(embed=config["embed"], width=config["width"], layers=config["layers"],
                                 heads=max(1, config["width"] // 64), ffn=config["width"] * 3)
    model.load_state_dict(blob["state_dict"])
    model.to(device).eval()
    pad = tokenizer.pad_token_id or 0

    guesses, elapsed = [], 0.0
    for start in range(0, len(rows), batch):
        chunk = rows[start:start + batch]
        built = []
        for row in chunk:
            names = list(row["options"])
            question = {"t": "choice", "ins": "What is the player asking for?",
                        "crit": {name: row["options"][name] for name in names}}
            built.append((names,) + build_sequence(tokenizer, row["text"], question, max_len=192))
        width = max(len(ids) for _, ids, _ in built)
        options = max(len(markers) for _, _, markers in built)
        input_ids = torch.full((len(chunk), width), pad, dtype=torch.long)
        attention = torch.zeros((len(chunk), width), dtype=torch.long)
        marker_pos = torch.zeros((len(chunk), options), dtype=torch.long)
        marker_mask = torch.zeros((len(chunk), options), dtype=torch.bool)
        for row_index, (_, ids, markers) in enumerate(built):
            input_ids[row_index, :len(ids)] = torch.tensor(ids)
            attention[row_index, :len(ids)] = 1
            marker_pos[row_index, :len(markers)] = torch.tensor(markers)
            marker_mask[row_index, :len(markers)] = True
        started = time.time()
        with torch.no_grad():
            logits = model(input_ids.to(device), attention.to(device), marker_pos.to(device), marker_mask.to(device))
        elapsed += time.time() - started
        for (names, _, _), best in zip(built, logits.argmax(-1).tolist()):
            guesses.append(names[min(best, len(names) - 1)])
    return guesses, elapsed / len(rows) * 1000


def teacher_guesses(rows, agent, limit):
    guesses, elapsed = [], 0.0
    for row in rows[:limit]:
        question = {"intent": {"type": "choice", "instructions": "What is the player asking for?",
                               "criteria": row["options"]}}
        started = time.time()
        answer = agent.predict(row["text"], question)["answers"]["intent"]
        elapsed += time.time() - started
        guesses.append(answer["choice"])
    return guesses, elapsed / max(1, len(guesses)) * 1000


def report(title, rows, guesses, ms):
    totals = defaultdict(lambda: [0, 0])
    for row, guess in zip(rows, guesses):
        group = "massive" if row["label"].startswith("massive:") else "catalogue"
        for key in (group, f"{group} {row['locale']}"):
            totals[key][1] += 1
            totals[key][0] += guess == row["label"]
    print(f"\n{title}  ({ms:.1f} ms per question)")
    for key in sorted(totals):
        correct, total = totals[key]
        if total >= 20:
            print(f"   {key:22} {correct / total:.3f}  ({total})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval", default="../data/eval.jsonl")
    parser.add_argument("--student", default="../checkpoints/student/student.pt")
    parser.add_argument("--teacher-limit", type=int, default=400)
    args = parser.parse_args()

    rows = load_rows(args.eval)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    import laya
    agent = laya.load("convaiinnovations/laya-multilingual")

    report("keyword baseline", rows, [keyword_guess(row) for row in rows], 0.0)
    guesses, ms = student_guesses(rows, args.student, agent.tok, device)
    report("student", rows, guesses, ms)
    subset = rows[:args.teacher_limit]
    guesses, ms = teacher_guesses(rows, agent, args.teacher_limit)
    report(f"laya teacher (first {len(subset)})", subset, guesses, ms)
