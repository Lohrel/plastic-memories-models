"""Automated data & prompt validator: run before any training or commit.

Catches the failure modes that silently hurt model quality:
- Duplicate dictionary keys in dialogue/roleplay/catalogue/taxonomy Python modules (AST scan)
- Taxonomy vs. catalogue drift (missing, unknown, or retired skills; empty lists)
- Cross-label normalized text collisions (English and Portuguese)
- Play-set leakage (training lines too close to unseen play-eval lines, or copying play-set scenes)
- String and generator hygiene (doubled words like "hey hey", unclosed asterisks, empty lines)
- Option token-budget overflows across all three cascade stages (gate, router, skills)

    HF_HUB_OFFLINE=1 python validate_data.py [--strict]
"""
import argparse
import ast
import collections
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_MODULES = [
    "catalogue.py", "taxonomy.py", "roleplay.py",
    "dialogues.py", "dialogues_more.py", "dialogues_lohrel.py",
    "dialogues_contrast.py", "dialogues_actor.py", "dialogues_pt.py",
    "dialogues_recorded.py",
]
PLAY_SET = HERE.parent / "data" / "play-eval.jsonl"
SCENE_RE = re.compile(r"\*([^*]+)\*")
REPEAT_WORD_RE = re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE)
ALLOWED_REPEATS = {"chop chop", "dig dig", "ok ok", "stop, stop", "hey, hey", "dance, dance"}
AFFECTION_ACTIONS = {"kiss", "i hug her", "i kiss her"}
# DATA.md: unseen play-set lines above 0.85 of a same-label training line must be marked seen or reworded.
LEAK_ERROR_SAME = 0.85
LEAK_ERROR_ANY = 0.92
LEAK_WARN_SAME = 0.75


def norm(text):
    return " ".join(text.strip().lower().rstrip(".!?").split())


def check_duplicate_dict_keys(paths):
    """AST scan for repeated literal keys inside any dict literal (Python silently drops earlier keys)."""
    errors = []
    for path in paths:
        tree = ast.parse(Path(path).read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Dict):
                continue
            seen = {}
            for key in node.keys:
                if isinstance(key, ast.Constant) and isinstance(key.value, str):
                    if key.value in seen:
                        errors.append(
                            f"duplicate dict key {key.value!r} in {Path(path).name} "
                            f"(lines {seen[key.value]} and {key.lineno})"
                        )
                    else:
                        seen[key.value] = key.lineno
    return errors


def check_taxonomy_and_catalogue(skills, beyond, taxonomy_mod, retired):
    errors = []
    skill_keys = set(skills)
    group_of_keys = set(taxonomy_mod.GROUP_OF)
    if "NONE" not in skill_keys:
        errors.append("catalogue.SKILLS is missing 'NONE'")
    missing_from_groups = (skill_keys - {"NONE"}) - group_of_keys
    missing_from_skills = group_of_keys - skill_keys
    if missing_from_groups:
        errors.append(f"skills in catalogue.SKILLS but not taxonomy.GROUP_OF: {sorted(missing_from_groups)}")
    if missing_from_skills:
        errors.append(f"skills in taxonomy.GROUP_OF but not catalogue.SKILLS: {sorted(missing_from_skills)}")
    active_retired = (skill_keys | group_of_keys) & set(retired)
    if active_retired:
        errors.append(f"retired skills still active in catalogue/taxonomy: {sorted(active_retired)}")
    for skill, group in taxonomy_mod.GROUP_OF.items():
        if group not in taxonomy_mod.GROUPS:
            errors.append(f"skill {skill} references unknown group {group!r}")
    for group, (category, desc) in taxonomy_mod.GROUPS.items():
        if category not in taxonomy_mod.CATEGORIES:
            errors.append(f"group {group} references unknown category {category!r}")
        if not desc.strip():
            errors.append(f"group {group} has empty description")
    for skill, (desc, lines) in skills.items():
        if not desc.strip():
            errors.append(f"skill {skill} has empty description")
        if not lines:
            errors.append(f"skill {skill} has no training lines")
    if not beyond:
        errors.append("catalogue.BEYOND has no training lines")
    return errors


def check_cross_label_collisions(labelled_lines, scope="en"):
    """Every normalized string must belong to at most one label."""
    by_norm = collections.defaultdict(set)
    for label, line in labelled_lines:
        by_norm[norm(line)].add(label)
    return [
        f"cross-label collision ({scope}): {text!r} under {sorted(labels)}"
        for text, labels in sorted(by_norm.items())
        if len(labels) > 1
    ]


def check_string_hygiene(labelled_lines):
    errors = []
    for label, line in labelled_lines:
        if not line or not line.strip():
            errors.append(f"empty line under {label}")
            continue
        if line != line.strip() or "  " in line:
            errors.append(f"whitespace glitch [{label}]: {line!r}")
        if line.count("*") % 2 != 0:
            errors.append(f"unclosed asterisk [{label}]: {line!r}")
        low = line.lower()
        match = REPEAT_WORD_RE.search(low)
        if match and not any(ok in low for ok in ALLOWED_REPEATS):
            errors.append(f"repeated word {match.group(0)!r} [{label}]: {line!r}")
    return errors


def check_play_set_leaks(labelled_lines, play_rows, scenes, folded):
    """Ensure unseen play-set lines and play-set scenes do not leak into training data."""
    errors, warnings = [], []
    play_scenes = {}
    for row in play_rows:
        for match in SCENE_RE.finditer(row["text"]):
            scene = match.group(1).strip().lower()
            if scene not in AFFECTION_ACTIONS:
                play_scenes[scene] = row["text"]

    for scene_line in scenes:
        for match in SCENE_RE.finditer(scene_line):
            scene = match.group(1).strip().lower()
            if scene in play_scenes:
                errors.append(
                    f"roleplay.SCENES copies play-set scene {scene_line!r} (from {play_scenes[scene]!r})"
                )

    for label, line in labelled_lines:
        for match in SCENE_RE.finditer(line):
            scene = match.group(1).strip().lower()
            if scene in play_scenes:
                warnings.append(
                    f"play-set scene in training [{label}]: {line!r} (from {play_scenes[scene]!r})"
                )

    train_norm = [(label, line, norm(line)) for label, line in labelled_lines]
    by_label = collections.defaultdict(list)
    for label, line, normed in train_norm:
        by_label[label].append((line, normed))

    for row in play_rows:
        if row.get("seen"):
            continue
        expected = folded.get(row["expected"], row["expected"])
        pn = norm(row["text"])
        best_same = (0.0, None)
        for line, ln in by_label.get(expected, []):
            if abs(len(pn) - len(ln)) / max(1, len(pn), len(ln)) > 0.35:
                continue
            r = difflib.SequenceMatcher(None, pn, ln).ratio()
            if r > best_same[0]:
                best_same = (r, line)
        if best_same[0] > LEAK_ERROR_SAME:
            errors.append(
                f"unseen play-set leak ({best_same[0]:.2f}) [{expected}]: "
                f"play={row['text']!r} ~ train={best_same[1]!r}"
            )
        elif best_same[0] >= LEAK_WARN_SAME:
            warnings.append(
                f"close to unseen play-set ({best_same[0]:.2f}) [{expected}]: "
                f"play={row['text']!r} ~ train={best_same[1]!r}"
            )
        # Also catch exact/near-exact copy under a DIFFERENT label.
        for label, line, ln in train_norm:
            if label == expected or abs(len(pn) - len(ln)) / max(1, len(pn), len(ln)) > 0.15:
                continue
            r = difflib.SequenceMatcher(None, pn, ln).ratio()
            if r >= LEAK_ERROR_ANY:
                errors.append(
                    f"unseen play-set cross-label copy ({r:.2f}): "
                    f"play({expected})={row['text']!r} ~ train({label})={line!r}"
                )
    return errors, warnings


def check_token_budgets():
    import test_budget
    errors = []
    for name in ("test_the_gate_options_fit", "test_the_router_options_fit",
                 "test_the_skill_options_fit_for_any_two_groups"):
        try:
            getattr(test_budget, name)()
        except AssertionError as exc:
            errors.append(f"token budget overflow ({name}): {exc}")
    return errors


def validate_all():
    import catalogue
    import dialogues_pt
    import evaluate_cascade
    import export_catalogue
    import roleplay
    import taxonomy

    errors, warnings = [], []
    errors += check_duplicate_dict_keys([HERE / name for name in DATA_MODULES])
    errors += check_taxonomy_and_catalogue(catalogue.SKILLS, catalogue.BEYOND, taxonomy, export_catalogue.RETIRED)

    en_lines = [(skill, line) for skill, (_, lines) in catalogue.SKILLS.items() for line in lines]
    en_lines += [(taxonomy.BEYOND, line) for line in catalogue.BEYOND]
    pt_lines = [(skill, line) for skill, lines in dialogues_pt.PT.items() for line in lines]
    pt_lines += [("NONE", line) for line in dialogues_pt.PT_TALK]
    pt_lines += [(taxonomy.BEYOND, line) for line in dialogues_pt.PT_BEYOND]

    errors += check_cross_label_collisions(en_lines, scope="en")
    errors += check_cross_label_collisions(pt_lines, scope="pt")
    errors += check_string_hygiene(en_lines)
    errors += check_string_hygiene(pt_lines)

    play_rows = [json.loads(line) for line in PLAY_SET.read_text(encoding="utf-8").splitlines() if line.strip()]
    leak_errors, leak_warnings = check_play_set_leaks(en_lines, play_rows, roleplay.SCENES, evaluate_cascade.FOLDED)
    errors += leak_errors
    warnings += leak_warnings
    errors += check_token_budgets()
    return errors, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate decision-model training data and prompts.")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = parser.parse_args(argv)
    errors, warnings = validate_all()
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    failed = bool(errors or (args.strict and warnings))
    print(f"validate_data: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
