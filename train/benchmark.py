"""Every measure we take of a cascade, in one run, written to benchmarks/<name>.md.

1. The play set (real lines, the ruler), by bucket, with every line still read wrong and how each
   stage read it.
2. The lines play showed stubborn (WATCH), read one by one.
3. Held-out training lines: the skills model within the right group (as the mod runs it) and the
   router, each with its top confusions. The held-out split is rebuilt with every pool, so these
   compare versions only roughly; the play set is what compares them exactly.

    python benchmark.py --name v15 --gate ../checkpoints/coarse-v9 --route ../checkpoints/route-v5 --skills ../checkpoints/clean-56m-v15
"""
import argparse
import collections
import json
import random
import time
from pathlib import Path

import onnxruntime

import taxonomy
from build_route_data import ROUTES
from catalogue import SKILLS
from evaluate_cascade import ROUTE, STAGE1, STAGE3, Hybrid, load_stage_shape, load_tokenizer, probabilities

try:
    from evaluate_cascade import FOLDED
except ImportError:
    # Wording from before the skills were folded (ADR 023): nothing to fold.
    FOLDED = {}

WATCH = [
    ("I'm stepped on mud... I'm going to take a bath.", "NONE"),
    ("You should Eat too, the food is delicious", "EAT"),
    ("Love you! *kiss*", "KISS"),
    ("let's share a meal now, shall we?", "EAT"),
    ("*Some minutes later* Let's head back home, follow me.", "FOLLOW"),
    ("Here is the tree, cut it down, please.", "CHOP"),
    ("tell me if you catch any fish", "NONE"),
]
HELD_OUT_SAMPLE = 6000


def play_set(cascade, rows):
    buckets = collections.defaultdict(lambda: [0, 0])
    wrong = []
    for row in rows:
        expected = FOLDED.get(row["expected"], row["expected"])
        category, group, read = cascade.decide(row["text"])
        # Beyond her, or nothing asked: doing nothing is right either way.
        right = read == expected or (expected in ("NONE", taxonomy.BEYOND) and read in ("NONE", taxonomy.BEYOND))
        kind = "talk" if expected == "NONE" else "request"
        for bucket in ("all", "player " + row.get("player", "?"), kind, "unseen" if not row.get("seen") else "seen"):
            buckets[bucket][0] += right
            buckets[bucket][1] += 1
        if not right:
            wrong.append((expected, category, group, read, row["text"]))
    return buckets, wrong


def held_out(skills, route, tokenizer, eval_path, route_shape=ROUTE, stage3=STAGE3):
    rows = [row for row in map(json.loads, open(eval_path)) if row["label"] in taxonomy.GROUP_OF]
    random.Random(0).shuffle(rows)
    rows = rows[:HELD_OUT_SAMPLE]
    skill_confusions, route_confusions = collections.Counter(), collections.Counter()
    skill_right = route_right = 0
    for row in rows:
        label, group = row["label"], taxonomy.GROUP_OF[row["label"]]
        options = {skill: SKILLS[skill][0] for skill in taxonomy.skills_in(group)}
        options["NONE"] = SKILLS["NONE"][0]
        read = max(probabilities(skills, tokenizer, row["text"], options, stage3).items(), key=lambda item: item[1])[0]
        skill_right += read == label
        if read != label:
            skill_confusions[f"{label} -> {read}"] += 1
        routed = max(probabilities(route, tokenizer, row["text"], ROUTES, route_shape).items(), key=lambda item: item[1])[0]
        route_right += routed == group
        if routed != group:
            route_confusions[f"{group} -> {routed}"] += 1
    return len(rows), skill_right, skill_confusions, route_right, route_confusions


def held_out_lines(session, tokenizer, eval_path, route_shape=ROUTE, stage3=STAGE3):
    total, skill_right, skill_confusions, route_right, route_confusions = held_out(
        session["skills"], session["route"], tokenizer, eval_path, route_shape=route_shape, stage3=stage3)
    return ["", f"## Held-out training lines ({total}, this pool's split)", "",
            f"- skills model within the right group: {skill_right / total:.3f}",
            "- its top confusions: " + ", ".join(f"{pair} ({count})" for pair, count in skill_confusions.most_common(12)),
            f"- router: {route_right / total:.3f}",
            "- its top confusions: " + ", ".join(f"{pair} ({count})" for pair, count in route_confusions.most_common(12))]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--gate", required=True)
    parser.add_argument("--route", required=True)
    parser.add_argument("--skills", required=True)
    parser.add_argument("--tokenizer", help="tokenizer name or folder (defaults to skills' folder or mmBERT-small)")
    parser.add_argument("--threads", type=int, default=4, help="CPU threads for ONNX Runtime")
    parser.add_argument("--set", default="../data/play-eval.jsonl")
    parser.add_argument("--eval", default="../data/eval.jsonl",
                        help="this pool's held-out split; 'none' when the models' own split is gone")
    args = parser.parse_args()
    tokenizer = load_tokenizer(args.tokenizer, args.skills, args.route, args.gate)
    opts = onnxruntime.SessionOptions()
    opts.intra_op_num_threads = args.threads
    session = {name: onnxruntime.InferenceSession(str(Path(folder) / "model-int8.onnx"), opts,
                                                  providers=["CPUExecutionProvider"])
               for name, folder in (("gate", args.gate), ("route", args.route), ("skills", args.skills))}
    stage1 = load_stage_shape(session["gate"], args.gate, STAGE1)
    route_shape = load_stage_shape(session["route"], args.route, ROUTE)
    stage3 = load_stage_shape(session["skills"], args.skills, STAGE3)
    cascade = Hybrid(session["gate"], session["route"], session["skills"], tokenizer, 0.6, False,
                     second_opinion=True, stage1=stage1, route_shape=route_shape, stage3=stage3)
    rows = [row for row in map(json.loads, open(args.set)) if not row["arguable"]]
    started = time.perf_counter()
    buckets, wrong = play_set(cascade, rows)
    ms_per_turn = (time.perf_counter() - started) / max(1, len(rows)) * 1000
    sizes = {name: (Path(folder) / "model-int8.onnx").stat().st_size / 1e6
             for name, folder in (("gate", args.gate), ("route", args.route), ("skills", args.skills))}
    tok_file = Path(args.skills) / "tokenizer.json"
    tok_mb = tok_file.stat().st_size / 1e6 if tok_file.exists() else 0.0
    total_mb = sum(sizes.values()) + tok_mb
    lines = [f"# Benchmark {args.name}", "",
             f"Models: gate `{args.gate}` ({sizes['gate']:.1f} MB), router `{args.route}` ({sizes['route']:.1f} MB), "
             f"skills `{args.skills}` ({sizes['skills']:.1f} MB)"
             + (f", tokenizer {tok_mb:.1f} MB (total {total_mb:.1f} MB)." if tok_mb else f" (models {total_mb:.1f} MB)."),
             f"Latency (play set avg, {args.threads} CPU threads): **{ms_per_turn:.1f} ms/turn**.", "",
             "## Play set", "", "| bucket | right | share |", "| --- | --- | --- |"]
    for bucket, (right, total) in sorted(buckets.items()):
        lines.append(f"| {bucket} | {right}/{total} | {right / total:.3f} |")
    lines += ["", "Still read wrong (expected, gate, group, read):", ""]
    lines += [f"- {expected} via {category} {group or '-'} -> {read} | {text}" for expected, category, group, read, text in wrong]
    lines += ["", "## Watched lines", ""]
    for text, expected in WATCH:
        category, group, read = cascade.decide(text)
        lines.append(f"- {'ok ' if read == expected else 'MISS'} {expected} -> {read} (via {category} {group or '-'}) | {text}")
    if args.eval == "none":
        lines += ["", "## Held-out training lines", "", "Not measured: this pool's held-out split no longer exists."]
    else:
        lines += held_out_lines(session, tokenizer, args.eval, route_shape=route_shape, stage3=stage3)
    out = Path("../benchmarks") / f"{args.name}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:14]))
    print("wrote", out)


if __name__ == "__main__":
    main()
