import json
exec(open("two_stage_escalation.py").read().split("n = len(play)")[0])
rows = [(r, *decide(r)) for r in play]
cut10 = sorted(least(r) for r, _, _ in rows)[round(len(rows) * 0.10)]
def least2(r):
    path = ["router"] + (["skills"] if router_says_request(r) else [])
    return min(conf(r, s, temps) for s in path)
cut20b = sorted(least2(r) for r in play)[round(len(play) * 0.20)]
pipes = {
  "DeepSeek V4.1 Flash alone (line only)": lambda r: llm[r["text"]]["skill"],
  "A: v14 hybrid, DeepSeek when gate and router disagree": lambda r: llm[r["text"]]["skill"] if disagree(r) else decide(r)[0],
  "B: router + skills, DeepSeek when they disagree": lambda r: llm[r["text"]]["skill"] if disagree2(r) else decide2(r),
  "B: same, also the least sure 20% (cut picked on the play set)": lambda r: llm[r["text"]]["skill"] if disagree2(r) or least2(r) < cut20b else decide2(r),
}
for name, f in pipes.items():
    t = {}
    for r in play:
        ok = right(r, f(r))
        for b in ["all", "lohrel" if r["player"] == "lohrel" else "zeh", "talk" if r["expected"] == "NONE" else "beyond" if r["expected"] == BEYOND else "request"] + ([] if r["seen"] else ["unseen"]):
            t.setdefault(b, [0, 0]); t[b][0] += ok; t[b][1] += 1
    cell = lambda b: f"{t[b][0]/t[b][1]:.3f}" if b in t else ""
    print(f"| 2026-11-26 | {name} | {len(play)} | {cell('all')} | {cell('lohrel')} | {cell('zeh')} | {cell('talk')} | {cell('request')} | {cell('unseen')} |")
