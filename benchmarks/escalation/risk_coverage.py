"""Does any confidence signal put the v14 pipeline's play-set errors at the bottom? (risk-coverage)"""
import json, numpy as np
exec(open("abstain_bench.py").read().split("score = sum")[0])  # decide/right/conf helpers
fit = json.load(open("abstain_fit_v14.json")); temps = fit["temps"]
def margin(r, s):
    p = sorted(r[s].values(), reverse=True); return p[0] - (p[1] if len(p) > 1 else 0)
signals = {
    "min stage confidence": lambda r, path: min(conf(r, s, temps) for s in path),
    "product of stage confidences": lambda r, path: float(np.prod([conf(r, s, temps) for s in path])),
    "last stage confidence": lambda r, path: conf(r, path[-1], temps),
    "min stage margin (raw)": lambda r, path: min(margin(r, s) for s in path),
}
rows = [(r, *decide(r)) for r in play]
n = len(rows)
print(f"{'signal':30} " + " ".join(f"{c:>12}" for c in ("cover 100%", "95%", "90%", "80%", "70%")) + "   errors in lowest 10% / 20%")
for name, f in signals.items():
    scored = sorted(((f(r, path), right(r, a)) for r, a, path in rows), key=lambda x: -x[0])
    cells = []
    for c in (1.0, 0.95, 0.9, 0.8, 0.7):
        k = round(n * c); ok = sum(x[1] for x in scored[:k]); cells.append(f"{ok}/{k}={ok/k:.3f}")
    low10 = sum(not x[1] for x in scored[-round(n*0.1):]); low20 = sum(not x[1] for x in scored[-round(n*0.2):])
    print(f"{name:30} " + " ".join(f"{c:>12}" for c in cells) + f"   {low10}/10, {low20}/10")
print("\nthe 10 errors, with min stage confidence and the stage that was least sure:")
for r, a, path in rows:
    if not right(r, a):
        cs = {s: round(conf(r, s, temps), 2) for s in path}
        print(f"  {r['expected']:11} -> {a:11} {cs}  | {r['text'][:60]}")
