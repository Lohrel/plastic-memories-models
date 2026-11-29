"""Try other wordings for the cascade's options on the shipped models, without retraining.

The models choose by reading each option's description, so a wording that is ambiguous (two options
that could both be right, or a line that fits no option) costs accuracy whatever the training data.
This runs the shipped hybrid (gate, router with its second opinion, skills) with a variant's wording
and reports the play-set score and exactly which lines it fixes and breaks against the shipped one.

    python wording_lab.py                 # every variant in VARIANTS
    python wording_lab.py --only actor    # one of them
    python wording_lab.py --probe "I'm going to take a bath."   # each stage's probabilities

Limits: the gate was exported with five option slots, so it can only be reworded; the router has two
slots to spare, the skills model room for more. A wording that helps here should then be trained with
(catalogue.py, taxonomy.py): a model reads new wording best once it has learned it.
"""
import argparse
import copy
import json

import onnxruntime
from transformers import AutoTokenizer

import taxonomy
from build_route_data import ROUTES
from catalogue import SKILLS
from evaluate_cascade import ROUTE, STAGE1, STAGE3, probabilities

MODELS = {"gate": "../checkpoints/coarse-v7/model-int8.onnx", "route": "../checkpoints/route-v4/model-int8.onnx",
          "skills": "../checkpoints/clean-56m-v14/model-int8.onnx"}
WIDEN_BELOW = 0.6


def shipped():
    """The wording the shipped models were trained with."""
    return {
        "categories": dict(taxonomy.CATEGORIES),
        "routes": dict(ROUTES),
        "skills": {skill: description for skill, (description, _) in SKILLS.items()},
        # Router options that are not groups but mean "do nothing", like TALKING.
        "quiet_routes": {"TALKING"},
        # Skills taken out: a line labelled with one is expected to come out as nothing.
        "removed": set(),
        # Skills merged into another: a line labelled with the first counts as right if read as the second.
        "merged": {},
    }


def variant(**changes):
    def apply(wording):
        for key, value in changes.items():
            if isinstance(value, dict) and key in ("categories", "routes", "skills"):
                wording[key].update(value)
            elif isinstance(value, set):
                wording[key] |= value
            elif key == "merged":
                wording[key].update(value)
            else:
                wording[key] = value
        return wording
    return apply


ACTOR_TALK = ("the player is talking, asking about the world, or telling what they themselves are doing "
              "or will do; nothing is asked of her")

VARIANTS = {
    # The user's idea: say who acts. Nothing at the gate or router covered "the player tells what they
    # themselves do"; only the skills' NONE did.
    "actor": variant(categories={"TALKING": ACTOR_TALK}, routes={"TALKING": ACTOR_TALK}),
    "actor-route-option": variant(routes={"PLAYER_OWN": "the player says what they themselves are doing "
                                                         "or are about to do, alone"},
                                  quiet_routes={"PLAYER_OWN"}),
    "actor-both": variant(categories={"TALKING": ACTOR_TALK}, routes={"TALKING": ACTOR_TALK,
                          "PLAYER_OWN": "the player says what they themselves are doing or are about to do, alone"},
                          quiet_routes={"PLAYER_OWN"}),
    # Every request option names her as the one who acts.
    "she-acts": variant(categories={
        "WORK": "the player asks her to do work: food and cooking, gathering, fetching or putting away "
                "items, crafting, farming and animals",
        "COMPANY": "the player asks her to come, go somewhere, stay, stop, rest, look at something, or "
                   "keep them safe",
        "AFFECTION": "the player asks her for affection or play: a hug, a kiss, a dance, a song, a "
                     "greeting, a playful shove, petting an animal, a gift, or to hear how she feels",
        "TALKING": ACTOR_TALK}),
    # Food: say who eats, and with whom.
    "food-who": variant(skills={
        "SHARE_MEAL": "eat a meal together with the player, both of them eating",
        "EAT": "eat something herself, the food is for her",
        "GIVE_FOOD": "give the player food for the player to eat, fetching it from a nearby chest if they "
                     "carry none"}),
    # Affection given back: the player's hug or kiss narrated at her is one she returns.
    "touch-back": variant(skills={
        "KISS": "kiss the player, or kiss them back",
        "HUG": "hug the player, or hug them back"}),
    # The user's question: is SHOW_MOOD a skill at all? Answering "how are you" is conversation.
    "no-show-mood": variant(removed={"SHOW_MOOD"}),
    "merge-eat": variant(merged={"EAT": "SHARE_MEAL"}, removed={"EAT"}),
}


class Lab:
    def __init__(self):
        self.tok = AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small")
        self.sessions = {name: onnxruntime.InferenceSession(path) for name, path in MODELS.items()}

    def decide(self, text, wording):
        gate = probabilities(self.sessions["gate"], self.tok, text, wording["categories"], STAGE1)
        category = max(gate.items(), key=lambda item: item[1])[0]
        if category in ("TALKING", taxonomy.BEYOND):
            return "NONE", gate, None, None
        routes = probabilities(self.sessions["route"], self.tok, text, wording["routes"], ROUTE)
        ranked = sorted(routes.items(), key=lambda item: -item[1])
        if ranked[0][0] in wording["quiet_routes"] | {taxonomy.BEYOND}:
            return "NONE", gate, routes, None
        groups = [(group, p) for group, p in ranked if group in taxonomy.GROUPS]
        chosen = [groups[0][0]]
        if groups[0][1] < WIDEN_BELOW and len(groups) > 1:
            chosen.append(groups[1][0])
        options = {skill: wording["skills"][skill] for group in chosen for skill in taxonomy.skills_in(group)
                   if skill not in wording["removed"]}
        options["NONE"] = wording["skills"]["NONE"]
        skills = probabilities(self.sessions["skills"], self.tok, text, options, STAGE3)
        return max(skills.items(), key=lambda item: item[1])[0], gate, routes, skills

    def score(self, rows, wording):
        right = {}
        for row in rows:
            read = self.decide(row["text"], wording)[0]
            expected = row["expected"]
            if expected in wording["removed"] and expected not in wording["merged"]:
                expected = "NONE"
            expected = wording["merged"].get(expected, expected)
            right[row["text"]] = read == expected or (expected == "BEYOND" and read == "NONE")
        return right


def summary(rows, right):
    def share(selected):
        selected = list(selected)
        return f"{sum(right[r['text']] for r in selected)}/{len(selected)}"
    return (f"all {share(rows)}  lohrel {share(r for r in rows if r.get('player') == 'lohrel')}  "
            f"zeh {share(r for r in rows if r.get('player') == 'zeh')}  "
            f"request {share(r for r in rows if r['expected'] not in ('NONE', 'BEYOND'))}  "
            f"talk {share(r for r in rows if r['expected'] == 'NONE')}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default="../data/play-eval.jsonl")
    parser.add_argument("--only")
    parser.add_argument("--probe")
    args = parser.parse_args()
    lab = Lab()
    if args.probe:
        read, gate, routes, skills = lab.decide(args.probe, shipped())
        for name, stage in (("gate", gate), ("route", routes), ("skills", skills)):
            if stage:
                top = sorted(stage.items(), key=lambda item: -item[1])[:4]
                print(f"{name:7}", "  ".join(f"{option} {p:.2f}" for option, p in top))
        print("read:", read)
        return
    rows = [row for row in map(json.loads, open(args.set)) if not row["arguable"]]
    base = lab.score(rows, shipped())
    print(f"{'shipped':20}", summary(rows, base))
    for name, change in VARIANTS.items():
        if args.only and name != args.only:
            continue
        wording = change(copy.deepcopy(shipped()))
        right = lab.score(rows, wording)
        print(f"{name:20}", summary(rows, right))
        for row in rows:
            if right[row["text"]] != base[row["text"]]:
                print("    ", "fixed " if right[row["text"]] else "BROKE ", row["expected"], "|", row["text"][:90])


if __name__ == "__main__":
    main()
