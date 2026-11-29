"""Run from benchmarks/escalation, after stage_probs.py (from train/). Calibration and abstention on the v14 hybrid, from stage_probs_v14.json (no models run here)."""
import json, sys
import numpy as np
from laya.calibrate import fit_temperature_map, fit_abstention_thresholds
from laya.common import temp_bucket

BEYOND, STAGES = "BEYOND", ("gate", "router", "skills")
data = json.load(open("stage_probs_v14.json"))
cal = data["calibration"]
play = [r for r in data["play"] if not r["arguable"]]

def decide(r):
    g = max(r["gate"], key=r["gate"].get)
    if g == "TALKING": return "NONE", ["gate"]
    if g == BEYOND: return BEYOND, ["gate"]
    ro = max(r["router"], key=r["router"].get)
    if ro in ("TALKING", BEYOND): return "NONE", ["gate", "router"]
    return max(r["skills"], key=r["skills"].get), ["gate", "router", "skills"]

def right(r, answer):
    return answer == r["expected"] or (r["expected"] == BEYOND and answer == "NONE")

def stage_target(r, stage):
    if stage == "gate": return r["want_gate"]
    if stage == "router": return r["want_router"]
    return r["expected"] if r["expected"] in r["skills"] else "NONE"

def record(r, stage):
    labels = list(r[stage]); p = np.array([r[stage][l] for l in labels])
    t = stage_target(r, stage)
    if t not in labels: return None
    onehot = np.zeros(len(labels)); onehot[labels.index(t)] = 1.0
    return (0, np.log(np.clip(p, 1e-12, 1)), onehot)

def conf(r, stage, temps):
    labels = list(r[stage]); z = np.log(np.clip(np.array([r[stage][l] for l in labels]), 1e-12, 1))
    T = temps[stage]["by"].get(temp_bucket(0, len(labels)), temps[stage]["T"])
    q = np.exp((z - z.max()) / T); q /= q.sum()
    return float(q.max())

score = sum(right(r, decide(r)[0]) for r in play)
print(f"replicated pipeline on play: {score}/{len(play)} = {score/len(play):.3f}\n")

temps, gates = {}, {}
for stage in STAGES:
    recs = [x for r in cal if stage in decide(r)[1] for x in [record(r, stage)] if x is not None]
    fit = fit_temperature_map(recs, compute_ece=True, seed=0)
    temps[stage] = {"T": float(fit["temperature"][0]), "by": {k: float(v) for k, v in fit.get("temperature_by_options", {}).items()}}
    gates[stage] = {e: fit_abstention_thresholds(recs, fit["temperature"], fit.get("temperature_by_options", {}), target_error=e)
                    for e in (0.02, 0.05, 0.10)}
    rep = fit.get("report", {})
    acc = np.mean([np.argmax(z) == np.argmax(t) for _, z, t in recs])
    print(f"{stage:7} calibration n={len(recs):5} acc={acc:.3f} T={temps[stage]['T']:.2f} by={temps[stage]['by']} "
          f"ECE before={rep.get('ece_before', rep.get('ece_uncalibrated', '?'))} after={rep.get('ece_after', rep.get('ece', '?'))}")
    for e, g in gates[stage].items(): print(f"          thresholds at {e:.0%} error: {g}")
print()

print("play set, per stage (where the stage was reached and its right answer was on offer):")
for stage in STAGES:
    rows = [r for r in play if stage in decide(r)[1] and stage_target(r, stage) in r[stage]]
    ok = [max(r[stage], key=r[stage].get) == stage_target(r, stage) for r in rows]
    c = [conf(r, stage, temps) for r in rows]
    wrong_c = sorted(round(x, 2) for x, k in zip(c, ok) if not k)
    print(f"  {stage:7} {sum(ok)}/{len(rows)} right; calibrated confidence of its {len(wrong_c)} wrong answers: {wrong_c}")
print()

def threshold(stage, r, e):
    g = gates[stage][e]; return g.get(temp_bucket(0, len(r[stage])), g.get("default", 0.0))

print("play set, whole pipeline, abstaining when any stage it passed through is below its fitted threshold:")
for e in (0.02, 0.05, 0.10):
    acted = asked = acted_right = caught = lost = 0
    for r in play:
        answer, path = decide(r)
        unsure = [s for s in path if conf(r, s, temps) < threshold(s, r, e)]
        ok = right(r, answer)
        if unsure:
            asked += 1; caught += not ok; lost += ok
        else:
            acted += 1; acted_right += ok
    print(f"  target {e:.0%}: acts on {acted}/{len(play)} at {acted_right}/{acted} = {acted_right/acted:.3f}; "
          f"abstains on {asked}: {caught} of them were wrong (caught), {lost} were right (lost)")
json.dump({"temps": temps, "gates": {s: {str(e): g for e, g in v.items()} for s, v in gates.items()}},
          open("abstain_fit_v14.json", "w"), indent=1)
