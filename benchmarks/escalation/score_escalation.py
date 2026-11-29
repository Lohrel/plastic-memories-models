import json, numpy as np
exec(open("escalation.py").read().split("rows = [(r, *decide(r))")[0])
llm = {x["text"]: x for x in json.load(open("llm_choice_deepseek.json"))}
v15 = {json.loads(l)["text"]: json.loads(l) for l in open("/home/lohrel/Projects/plastic-memories/models/data/play-eval.jsonl") if l.strip()}
temps = json.load(open("abstain_fit_v14.json"))["temps"]
rows = [(r, *decide(r)) for r in play]
cut10 = sorted(least(r) for r, _, _ in rows)[round(len(rows) * 0.10)]
triggers = {
    "no escalation (v14 today)": lambda r: False,
    "DeepSeek on every line": lambda r: True,
    "gate and router disagree": disagree,
    "disagree OR bottom 10%": lambda r: disagree(r) or least(r) < cut10,
    "disagree OR bottom 10% OR nothing-but-router>=0.05": lambda r: disagree(r) or least(r) < cut10 or near_request(r, 0.05),
}
def score(labels):
    out = {}
    for name, f in triggers.items():
        ok = esc = fixed = broke = 0
        for r, a, _ in rows:
            exp = labels(r)
            rr = dict(r, expected=exp)
            final = llm[r["text"]]["skill"] if f(r) else a
            ok += right(rr, final); esc += f(r)
            if f(r): fixed += right(rr, final) and not right(rr, a); broke += right(rr, a) and not right(rr, final)
        out[name] = (ok, esc, fixed, broke)
    return out
main = score(lambda r: r["expected"])
newer = score(lambda r: v15[r["text"]]["expected"])
n = len(rows)
print(f"{'':52} {'escalated':>9}  {'v14 labels':>14} {'fixed':>5} {'broke':>5}   {'v15 labels':>14}")
for name in triggers:
    ok, esc, fixed, broke = main[name]; ok2 = newer[name][0]
    print(f"{name:52} {esc:>9}  {ok:>3}/{n} = {ok/n:.3f} {fixed:>5} {broke:>5}   {ok2:>3}/{n} = {ok2/n:.3f}")
secs = sorted(x["seconds"] for x in llm.values())
print(f"\nDeepSeek latency (4 at a time): median {np.median(secs):.2f} s, p90 {np.percentile(secs,90):.2f} s, max {max(secs):.2f} s")
f = triggers["disagree OR bottom 10% OR nothing-but-router>=0.05"]
print("\nescalated lines (widest trigger): pipeline -> DeepSeek, expected")
for r, a, _ in rows:
    if f(r):
        d = llm[r["text"]]["skill"]; mark = "FIXED" if right(r, d) and not right(r, a) else "BROKE" if right(r, a) and not right(r, d) else ("ok" if right(r, d) else "both wrong")
        print(f"  {mark:10} {a:11} -> {d:11} want {r['expected']:11} | {r['text'][:62]}")
print("\nDeepSeek alone: its wrong answers")
for r, a, _ in rows:
    d = llm[r["text"]]["skill"]
    if not right(r, d): print(f"  {d:11} want {r['expected']:11} (pipeline {a}) | {r['text'][:62]}")
