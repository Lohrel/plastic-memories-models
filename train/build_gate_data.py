"""Build the gate's training pool: is the player asking for something, or just talking?

The skill model has to answer two questions at once — "is this a request at all" and "which of the
fifteen" — and it is measurably bad at the first one. Play scoring showed it reading greetings and
gibberish as requests, while a model trained on the same data with a sharper objective has one
boundary to learn instead of sixteen.

It is the same shape as the skill model: an utterance, a set of described options, and which option
is right. There are simply only ever two options, so the sequence is short and the model is quick.

    python build_gate_data.py --pool ../data/pool.jsonl --out ../data/gate-pool.jsonl
"""
import argparse
import json

# The coarse question: what kind of thing is being asked for, if anything. Narrowing to a category
# before choosing a skill measurably beats choosing among all of them at once, mostly because the
# skills that get confused with each other live in different categories.
TALKING = "TALKING"
CRITERIA = {
    "LABOUR": "the player wants work done: food, cooking, wood, fishing, fetching things",
    "PRESENCE": "the player wants the villager to come, stay, sit, or pay attention to them",
    "SOCIAL": "the player wants affection or play: a hug, a kiss, a dance, a greeting, a shove",
    TALKING: "the player is talking, asking about the world, or saying nothing in particular",
}
OF_SKILL = {
    "COOK": "LABOUR", "GIVE_FOOD": "LABOUR", "CHOP": "LABOUR", "FISH": "LABOUR",
    "HARVEST": "LABOUR", "HUNT": "LABOUR", "PROSPECT": "LABOUR", "GIVE_ITEM": "LABOUR",
    "TRADE": "LABOUR", "GUARD": "LABOUR",
    "FOLLOW": "PRESENCE", "WAIT": "PRESENCE", "FACE_PLAYER": "PRESENCE", "SIT": "PRESENCE",
    "GO_HOME": "PRESENCE",
    "WAVE": "SOCIAL", "HUG": "SOCIAL", "KISS": "SOCIAL", "DANCE": "SOCIAL",
    "PUNCH_PLAYER": "SOCIAL", "SHOW_MOOD": "SOCIAL",
}

# MASSIVE's own intents, split by whether the speaker wants something done. Questions, greetings and
# chat are what teach the gate to keep quiet, and they are the half our corpus is thinnest on.
TALKING_PREFIXES = ("qa_", "general_", "social_query", "recommendation_", "news_query",
                    "datetime_query", "weather_query", "email_query", "calendar_query",
                    "transport_query", "cooking_query", "music_query", "takeaway_query",
                    "iot_hue_lightup", "play_podcasts", "lists_query", "alarm_query")


def gate_label(label):
    """Our own skills map to their category. MASSIVE lends its questions and chat, nothing else.

    Its commands were tried as a category of their own and made things worse: "order me a pizza"
    and "bring me some food" are the same sentence, so asking the model to call one somebody
    else's errand and the other work taught it that anything about food is not our business.
    """
    if not label.startswith("massive:"):
        return TALKING if label == "NONE" else OF_SKILL[label]
    intent = label[len("massive:"):]
    return TALKING if intent.startswith(TALKING_PREFIXES) else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pool", default="../data/pool.jsonl")
    parser.add_argument("--out", default="../data/gate-pool.jsonl")
    parser.add_argument("--repeat", type=int, default=5,
                        help="how many times to repeat our own categories. MASSIVE outnumbers them "
                             "nine to one, and the distinctions we need are the rare ones")
    args = parser.parse_args()

    counts = {name: 0 for name in CRITERIA}
    with open(args.pool, encoding="utf-8") as source, open(args.out, "w", encoding="utf-8") as out:
        for line in source:
            row = json.loads(line)
            label = gate_label(row["label"])
            if label is None:
                continue
            times = args.repeat if label in ("LABOUR", "PRESENCE", "SOCIAL") else 1
            counts[label] += times
            for _ in range(times):
                out.write(json.dumps({"text": row["text"], "locale": row["locale"], "label": label,
                                      "options": CRITERIA}, ensure_ascii=False) + "\n")
    total = sum(counts.values())
    print(f"wrote {args.out}: {total} rows")
    for name, count in sorted(counts.items(), key=lambda item: -item[1]):
        print(f"  {name:<10} {count:>7} ({100 * count / total:.0f}%)")


if __name__ == "__main__":
    main()
