"""Build the category stage's training pool: work, company, affection, just talking, or beyond her.

Stage 1 of the cascade (ADR 014). Same shape as the other stages: an utterance, described options,
and which one is right. Our own rows are repeated because MASSIVE, which lends its chat and
questions to TALKING, outnumbers them many times over.

    python build_gate_data.py --pool ../data/pool.jsonl --out ../data/coarse-pool.jsonl
"""
import argparse
import json
import random

import taxonomy

# Stage 1 of the cascade (ADR 014): what kind of thing is being asked for, if anything, including
# something no villager could do. The categories live in taxonomy.py, shared with the other stages.
TALKING = "TALKING"
CRITERIA = taxonomy.CATEGORIES


# MASSIVE's own intents, split by whether the speaker wants something done. Questions, greetings and
# chat are what teach the gate to keep quiet, and they are the half our corpus is thinnest on.
TALKING_PREFIXES = ("qa_", "general_", "social_query", "recommendation_", "news_query",
                    "datetime_query", "weather_query", "email_query", "calendar_query",
                    "transport_query", "cooking_query", "music_query", "takeaway_query",
                    "iot_hue_lightup", "play_podcasts", "lists_query", "alarm_query")


def gate_label(row):
    """Our own rows map to their category. MASSIVE lends its questions and chat, nothing else.

    Its commands were tried as a category of their own and made things worse: "order me a pizza"
    and "bring me some food" are the same sentence, so asking the model to call one somebody
    else's errand and the other work taught it that anything about food was not our business.
    "Beyond her" is trained on our own requests instead (roleplay.BEYOND).
    """
    label = row["label"]
    if not label.startswith("massive:"):
        return taxonomy.category_of(row.get("origin", label))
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
    rng = random.Random(0)
    with open(args.pool, encoding="utf-8") as source, open(args.out, "w", encoding="utf-8") as out:
        for line in source:
            row = json.loads(line)
            label = gate_label(row)
            if label is None:
                continue
            # Our own rows, talk included, are what the game will see; MASSIVE's chat only fills in.
            # Repeating our requests but not our talk made the gate see a request five times for every
            # line of roleplay talk: 89% of its pool asked for something, where play is half talk.
            times = 1 if row["label"].startswith("massive:") else args.repeat
            counts[label] += times
            for _ in range(times):
                # Shuffled per row: the answer is in the descriptions, never in the position.
                names = list(CRITERIA)
                rng.shuffle(names)
                out.write(json.dumps({"text": row["text"], "locale": row["locale"], "source": row["source"],
                                      "written": row["written"], "label": label,
                                      "options": {name: CRITERIA[name] for name in names}},
                                     ensure_ascii=False) + "\n")
    total = sum(counts.values())
    print(f"wrote {args.out}: {total} rows")
    for name, count in sorted(counts.items(), key=lambda item: -item[1]):
        print(f"  {name:<10} {count:>7} ({100 * count / total:.0f}%)")


if __name__ == "__main__":
    main()
