"""Write the wording the models were trained with, for the mod's CatalogueContractTest.

The mod reads its own words as the models' options; this file is what its test checks them against.
Skills retired from the catalogue stay listed without a group: the mod keeps them in SkillId, whose
order is sent over the network, and never offers them.

    python export_catalogue.py --models "coarse-v7, route-v5, clean-56m-v15" \\
        --out ".../Plastic Memories Project/src/test/resources/decision/catalogue_v15.json"
"""
import argparse
import json

import taxonomy
from build_route_data import ROUTES
from catalogue import SKILLS
from evaluate_cascade import INSTRUCTIONS

# Retired 2026-09-25 (ADR 023 and ADR 024 in the mod), with the wording they last had.
RETIRED = {
    "SHARE_MEAL": "sit down and eat a meal together with the player",
    "SHOW_MOOD": "say plainly how they feel right now",
    "WAVE": "wave at the player",
    "BOW": "bow to the player, or curtsy",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", required=True, help="which models this wording is for, for the note")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    skills = {skill: {"description": description, "group": taxonomy.GROUP_OF.get(skill)}
              for skill, (description, _) in SKILLS.items()}
    skills.update({skill: {"description": description, "group": None} for skill, description in RETIRED.items()})
    catalogue = {
        "note": "Exported by laya-spike/train/export_catalogue.py for the models " + args.models
                + ". The mod's wording must match this exactly.",
        "instructions": INSTRUCTIONS,
        "categories": taxonomy.CATEGORIES,
        "groups": {group: {"category": category, "description": description}
                   for group, (category, description) in taxonomy.GROUPS.items()},
        "routes": ROUTES,
        "skills": skills,
    }
    with open(args.out, "w", encoding="utf-8") as out:
        json.dump(catalogue, out, ensure_ascii=False, indent=1)
        out.write("\n")
    print("wrote", args.out, len(skills), "skills")


if __name__ == "__main__":
    main()
