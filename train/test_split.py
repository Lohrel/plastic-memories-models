"""Checks for split.py's hold-out: python test_split.py (no test runner needed)."""
import random
from split import hold_out, hold_out_massive


def row(text, locale, label, source, written=False):
    return {"text": text, "locale": locale, "label": label, "source": source, "written": written}


def pool():
    rows = []
    for n in range(50):
        source = f"hey nadia, chop some wood {n}"
        rows += [row(source, "en", "CHOP", source), row(f"ei nadia, corta lenha {n}", "pt", "CHOP", source),
                 row(f"hé nadia, coupe du bois {n}", "fr", "CHOP", source)]
    for n in range(20):
        source = f"cut down that tree for me {n}"
        rows += [row(source, "en", "CHOP", source, True), row(f"corta aquela árvore {n}", "pt", "CHOP", source, True)]
    return rows


def test_a_line_is_held_out_in_every_language_or_none():
    train, held = hold_out(pool())
    train_sources = {r["source"] for r in train}
    assert held and all(r["source"] not in train_sources for r in held)
    assert {r["locale"] for r in held} == {"en", "pt", "fr"}


def test_hand_written_lines_are_never_held_out():
    train, held = hold_out(pool())
    assert not any(r["written"] for r in held)
    assert sum(r["written"] for r in train) == 40


def test_a_held_out_text_that_training_also_has_is_not_scored():
    # Translation collapses different English lines onto one string ("ich habe nicht geschlafen.").
    rows = pool()
    for r in rows:
        if r["locale"] == "pt":
            r["text"] = "corta lenha"
    train, held = hold_out(rows)
    assert "corta lenha" not in {r["text"] for r in held}
    assert {r["text"] for r in train}.isdisjoint({r["text"] for r in held})


def test_a_pool_without_sources_is_refused():
    rows = pool()
    rows[0]["source"] = None
    try:
        hold_out(rows)
    except ValueError:
        return
    raise AssertionError("a row with no English source was split")


def test_about_a_fifth_of_the_generated_lines_is_held_out():
    _, held = hold_out(pool())
    assert 4 <= len({r["source"] for r in held}) <= 18


def test_every_stage_holds_out_the_same_lines():
    # The gate and the router relabel the pool (CHOP becomes WORK, GATHERING); benchmark.py scores the
    # router on the skills model's held-out lines, which must not be in the router's training.
    skills_pool = pool()
    router_pool = [dict(r, label="GATHERING") for r in skills_pool]
    _, skills_held = hold_out(skills_pool)
    router_train, _ = hold_out(router_pool)
    assert {r["source"] for r in skills_held}.isdisjoint({r["source"] for r in router_train})


def test_massive_hold_out_scales_for_english_only():
    small = [row(f"utterance {n}", "en", "massive:qa_factoid", f"utterance {n}") for n in range(100)]
    train, held = hold_out_massive(small, random.Random(0))
    assert len(held) == 10 and len(train) == 90
    assert hold_out_massive([], random.Random(0)) == ([], [])


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
