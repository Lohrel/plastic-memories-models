"""Ask the reply LLM (the mod's provider.json: NanoGPT, DeepSeek V4.1 Flash) to choose the skill for each
play-set line; save raw answers and timings. Run from ~/Projects/plastic-memories/models/train (v14 catalogue). Key never printed."""
import concurrent.futures, difflib, json, os, re, sys, time, urllib.request
sys.path.insert(0, os.getcwd())
from catalogue import SKILLS

CFG = json.load(open("/home/lohrel/.local/share/PrismLauncher/instances/PlasticMemories test/minecraft/config/plastic_memories/provider.json"))
OPTIONS = {k: v[0] for k, v in SKILLS.items()}
OPTIONS["BEYOND"] = ("asked for something no villager could or would do: hurt a person or villager, steal, destroy "
                     "someone's things, build, fly, travel to other worlds, change weather or time, make things appear")
EXAMPLES = [  # own wording, checked below against the play set
    "Any form of asking counts: an order, a question, a wish or a suggestion that she should (\"you ought to get some sleep\" is SLEEP).",
    "Doing it together counts as asking her (\"we could go pick some wheat\" is HARVEST).",
    "Affection given to her is one she returns (\"*squeezes her hand*\" is HOLD_HANDS).",
    "Fighting monsters is DEFEND_ME; hurting a person or villager is BEYOND.",
    "Two asks in one line: the one she would do now.",
    "Items asked for are fetched: food is GIVE_FOOD, materials are FETCH_ITEM. CHOP, PROSPECT and HUNT only when chopping, mining or hunting is said outright.",
    "NONE when the player only describes their own doings or plans (\"I'll go water the garden\"), hints at a need (\"I'm thirsty\"), asks about her or the world, comments on a task already going, thanks, greets, reacts, sets a scene, or asks for a gesture such as a wave or a bow.",
]
play = [json.loads(l) for l in open("../data/play-eval.jsonl", encoding="utf-8") if l.strip()]
for rule in EXAMPLES:
    for quote in re.findall(r'"([^"]+)"', rule):
        for row in play:
            ratio = difflib.SequenceMatcher(None, quote.lower(), row["text"].lower()).ratio()
            assert ratio < 0.7, (quote, row["text"], ratio)

SYSTEM = ("You read one chat line a Minecraft player wrote to their NPC companion and decide what, if anything, "
          "the player is asking HER to do. Choose exactly one option ID.\n\nRules:\n- " + "\n- ".join(EXAMPLES) +
          "\n\nOptions:\n" + "\n".join(f"{k}: {v}" for k, v in OPTIONS.items()) +
          '\n\nAnswer with only JSON: {"skill": "<ID>"}')

def ask(text):
    body = json.dumps({"model": CFG["model"], "temperature": 0, "max_tokens": 300,
                       "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]}).encode()
    req = urllib.request.Request(CFG["endpoint"].rstrip("/") + "/chat/completions", data=body,
                                 headers={"Authorization": "Bearer " + CFG["apiKey"], "Content-Type": "application/json"})
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.load(resp)
        raw = data["choices"][0]["message"]["content"] or ""
        usage = data.get("usage", {})
    except Exception as exc:
        return {"raw": "", "error": type(exc).__name__ + ": " + str(exc)[:200], "seconds": time.time() - start, "skill": "NONE"}
    m = re.search(r'"skill"\s*:\s*"([A-Z_]+)"', raw)
    skill = m.group(1) if m and m.group(1) in OPTIONS else "NONE"  # fail closed
    return {"raw": raw[:300], "skill": skill, "valid": bool(m and m.group(1) in OPTIONS), "seconds": time.time() - start, "usage": usage}

if __name__ == "__main__":
    print("system prompt", len(SYSTEM), "chars", file=sys.stderr)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results = list(pool.map(ask, [row["text"] for row in play]))
    json.dump([dict(text=row["text"], **res) for row, res in zip(play, results)],
              open("../benchmarks/escalation/llm_choice_deepseek.json", "w"), indent=1)
    print("done", len(results), "errors", sum("error" in r for r in results), "invalid", sum(not r.get("valid", False) for r in results))
