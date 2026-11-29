"""ADR 024's two stages (router -> skills, no gate), with escalation when router and skills disagree."""
import json
exec(open("score_escalation.py").read().split("def score(labels)")[0])
def decide2(r):
    ro = top(r["router"])
    if ro == BEYOND: return BEYOND
    if ro == "TALKING": return "NONE"
    return top(r["skills"])
def skills_says_request(r): return top(r["skills"]) != "NONE"
def router_says_request(r): return top(r["router"]) not in TALKY
def disagree2(r):  # router talk but skills (on the router's best request group) names a skill, or the reverse
    return router_says_request(r) != skills_says_request(r)
n = len(play)
for name, trig in [("two stages, no escalation", lambda r: False),
                   ("two stages, escalate when router and skills disagree", disagree2),
                   ("two stages, escalate on disagreement with skills >= 0.5", lambda r: disagree2(r) and (router_says_request(r) or max(v for k, v in r["skills"].items() if k != "NONE") >= 0.5))]:
    ok = esc = fixed = broke = 0; notes = []
    for r in play:
        a = decide2(r); final = llm[r["text"]]["skill"] if trig(r) else a
        ok += right(r, final); esc += trig(r)
        if right(r, final) and not right(r, a): fixed += 1; notes.append(f"    FIXED {a} -> {final} | {r['text'][:60]}")
        if right(r, a) and not right(r, final): broke += 1; notes.append(f"    BROKE {a} -> {final} want {r['expected']} | {r['text'][:60]}")
    print(f"{name:58} escalated {esc:>3}/{n}  {ok}/{n} = {ok/n:.3f}  fixed {fixed} broke {broke}")
    for x in notes: print(x)
cal_esc = sum(disagree2(r) for r in cal)
print(f"\nrouter/skills disagreement on the 3000 generated lines: {cal_esc} ({cal_esc/len(cal):.1%})")

print()
def least2(r):
    path = ["router"] + (["skills"] if router_says_request(r) else [])
    return min(conf(r, s, temps) for s in path)
for frac in (0.10, 0.15, 0.20):
    cut = sorted(least2(r) for r in play)[round(n * frac)]
    for name, trig in [(f"disagree OR least-sure bottom {frac:.0%}", lambda r: disagree2(r) or least2(r) < cut)]:
        ok = esc = fixed = broke = 0
        for r in play:
            a = decide2(r); final = llm[r["text"]]["skill"] if trig(r) else a
            ok += right(r, final); esc += trig(r); fixed += right(r, final) and not right(r, a); broke += right(r, a) and not right(r, final)
        print(f"two stages, {name:42} escalated {esc:>3}/{n}  {ok}/{n} = {ok/n:.3f}  fixed {fixed} broke {broke}")
