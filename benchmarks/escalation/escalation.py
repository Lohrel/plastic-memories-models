"""Which play lines would escalate to the LLM under each trigger, and how many errors that covers."""
import json, numpy as np
exec(open("abstain_bench.py").read().split("score = sum")[0])
temps = json.load(open("abstain_fit_v14.json"))["temps"]
TALKY = ("TALKING", BEYOND)
def top(d): return max(d, key=d.get)
def gate_req(r): return top(r["gate"]) not in TALKY
def router_req(r): return top(r["router"]) not in TALKY
def disagree(r): return gate_req(r) != router_req(r)
def least(r): return min(conf(r, s, temps) for s in decide(r)[1])
def near_request(r, x):  # answered nothing, but the router gives some group at least x
    return decide(r)[0] == "NONE" and max(p for g, p in r["router"].items() if g not in TALKY) >= x
rows = [(r, *decide(r)) for r in play]
cut10 = sorted(least(r) for r, _, _ in rows)[round(len(rows) * 0.10)]
cut20 = sorted(least(r) for r, _, _ in rows)[round(len(rows) * 0.20)]
triggers = {
    "gate and router disagree": disagree,
    "least-sure step in bottom 10%": lambda r: least(r) < cut10,
    "disagree OR bottom 10%": lambda r: disagree(r) or least(r) < cut10,
    "disagree OR bottom 20%": lambda r: disagree(r) or least(r) < cut20,
    "disagree OR nothing-but-router>=0.05": lambda r: disagree(r) or near_request(r, 0.05),
    "disagree OR bottom 10% OR nothing-but-router>=0.05": lambda r: disagree(r) or least(r) < cut10 or near_request(r, 0.05),
}
print(f"{'trigger':52} {'escalates':>10} {'errors in it':>13} {'errors left':>12}  pipeline if the LLM were perfect")
for name, f in triggers.items():
    esc = [(r, a) for r, a, _ in rows if f(r)]
    caught = sum(not right(r, a) for r, a in esc)
    total_wrong = sum(not right(r, a) for r, a, _ in rows)
    print(f"{name:52} {len(esc):>4}/{len(rows)} {caught:>9}/{total_wrong} {total_wrong-caught:>8}      {(len(rows)-(total_wrong-caught))}/{len(rows)} = {(len(rows)-(total_wrong-caught))/len(rows):.3f}")
f = triggers["disagree OR bottom 10% OR nothing-but-router>=0.05"]
print("\nerrors NOT escalated by the widest trigger:")
for r, a, _ in rows:
    if not right(r, a) and not f(r): print(f"  {r['expected']:10} -> {a:10} gate {top(r['gate'])} {max(r['gate'].values()):.2f}, router {top(r['router'])} {max(r['router'].values()):.2f} | {r['text'][:60]}")
cal_rows = [(r, *decide(r)) for r in cal]
cal_esc = sum(1 for r, _, _ in cal_rows if disagree(r) or least(r) < cut10 or near_request(r, 0.05))
print(f"\nsame widest trigger on the 3000 generated lines: escalates {cal_esc} ({cal_esc/len(cal):.1%})")
