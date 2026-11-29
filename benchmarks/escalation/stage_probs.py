"""Run the shipped v14 hybrid (gate coarse-v7, router route-v4, skills clean-56m-v14) over held-out
generated lines and the play set, saving every stage's probabilities, for abstain experiments.
Run from ~/Projects/plastic-memories/models/train (v14 wording). Mirrors evaluate_cascade.Hybrid with --second-opinion."""
import json, os, random, sys
sys.path.insert(0, os.getcwd())
import numpy as np, onnxruntime, taxonomy
from transformers import AutoTokenizer
from evaluate_cascade import probabilities, STAGE1, ROUTE, STAGE3, NOTHING, SKILLS
from build_route_data import ROUTES

S = "/home/lohrel/Projects/plastic-memories/models"
tok = AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small")
load = lambda p: onnxruntime.InferenceSession(p, providers=["CPUExecutionProvider"])
gate, route, skills = load(f"{S}/checkpoints/coarse-v7/model-int8.onnx"), load(f"{S}/checkpoints/route-v4/model-int8.onnx"), load(f"{S}/checkpoints/clean-56m-v14/model-int8.onnx")
WIDEN = 0.6

def run(text):
    g = probabilities(gate, tok, text, taxonomy.CATEGORIES, STAGE1)
    r = probabilities(route, tok, text, ROUTES, ROUTE)
    ranked = sorted(r.items(), key=lambda i: -i[1])
    groups = [(k, p) for k, p in ranked if k in taxonomy.GROUPS]
    chosen = [groups[0][0]] + ([groups[1][0]] if groups[0][1] < WIDEN and len(groups) > 1 else [])
    opts = {s: SKILLS[s][0] for grp in chosen for s in taxonomy.skills_in(grp)}
    s = probabilities(skills, tok, text, dict(opts, **NOTHING), STAGE3)
    as_float = lambda d: {k: float(v) for k, v in d.items()}
    return {"gate": as_float(g), "router": as_float(r), "skills": as_float(s), "groups": chosen}

def targets(label):
    if label in ("NONE", taxonomy.BEYOND):
        return {"want_gate": taxonomy.category_of(label), "want_router": "TALKING" if label == "NONE" else label}
    return {"want_gate": taxonomy.category_of(label), "want_router": taxonomy.GROUP_OF[label]}

out = {"calibration": [], "play": []}
play = [json.loads(l) for l in open("../data/play-eval.jsonl", encoding="utf-8") if l.strip()]
play_texts = {row["text"].strip().lower() for row in play}
pool, seen = [], set()
for line in open(f"{S}/data/eval.jsonl", encoding="utf-8"):
    row = json.loads(line)
    label = row["label"]
    if label not in taxonomy.GROUP_OF and label not in ("NONE", taxonomy.BEYOND):
        continue
    key = row["text"].strip().lower()
    if key in seen or key in play_texts:
        continue
    seen.add(key)
    pool.append((row["text"], label))
random.Random(0).shuffle(pool)
pool = pool[: int(sys.argv[1]) if len(sys.argv) > 1 else 3000]
for i, (text, label) in enumerate(pool):
    out["calibration"].append(dict(text=text, expected=label, **targets(label), **run(text)))
    if i % 500 == 0:
        print("calibration", i, file=sys.stderr, flush=True)
for row in play:
    out["play"].append(dict(text=row["text"], expected=row["expected"], arguable=row["arguable"], seen=row["seen"],
                            player=row.get("player", "lohrel"), **targets(row["expected"]), **run(row["text"])))
json.dump(out, open("../benchmarks/escalation/stage_probs_v14.json", "w"))
print("saved", len(out["calibration"]), "calibration lines,", len(out["play"]), "play lines")
