# Abstain and LLM escalation on the v14 pipeline (2026-11-26)

The question: can Laya 0.5.5's abstain make the shipped models step aside on the lines they get wrong,
so that the reply LLM chooses instead? Measured on the play set (179 scored lines, `main` labels)
with the shipped v14 models: gate coarse-v7, router route-v4, skills clean-56m-v14. The mod side is
ADR 028 (proposed). Scripts: `benchmarks/escalation/`.

## 1. Laya 0.3.6 -> 0.5.5

- Installed 2026-11-26 in `.venv` (a spare copy in `~/.venvs/laya-055`). Torch, transformers and
  onnxruntime unchanged; 0.5.5 adds `vegaml` and `cryptography` as dependencies.
- **Token sequences are byte-identical**: `sequence_parity.py` hashes every sequence the pipeline
  builds for the play set (196 lines x gate, router and each group's skills question, 2,744
  sequences) under both versions, the same hash. `build_head` is the old code moved out; option
  truncation is the same 48 tokens; the only change is a fix for a state with no room left, which
  our budgets never reach. The models and the mod's Java sequence builder are unaffected.
- v14 reproduces on 0.5.5: 169/179 = 0.944, as recorded.
- Score v14 from `main` (v14 wording): from `wording-v15` it reads 0.911, the options it was not
  trained on.

What 0.5.5 adds, and what fits us:

| feature | for our models (classic encoders, ONNX in Java) |
| --- | --- |
| `abstain`, conformal `prediction_set`, `unbound`, `route`, `agent.fit` | no: the vega engine, a frozen LLM reader of 0.8B or more per decision |
| `Learner`, `Escalator` (learning from confirmed answers) | no: `vegaml-learn` is noncommercial only (PolyForm Noncommercial 1.0.0) |
| `calibrate.py`: temperatures, abstain thresholds per option count, binning | yes: fitted from logits in Python, plain numbers in Java |
| `option_order` rotations; the parallel option layout | possible; our builders already shuffle option order |

## 2. Calibration and abstain thresholds

`stage_probs.py` runs the three models over 3,000 held-out generated lines (`data/eval.jsonl`, our
skills and NONE only, deduplicated, no play line) and the play set, saving every stage's
probabilities (`stage_probs_v14.json`, kept local). `abstain_bench.py` fits each stage on its own.

| stage | generated lines | accuracy there | temperature | thresholds at 5% / 2% error |
| --- | --- | --- | --- | --- |
| gate (5 options) | 3000 | 0.920 | 3.15 | 0.889 / 0.954 |
| router (14) | 2657 | 0.943 | 3.14 | 0.336 / 0.970 |
| skills (up to 11) | 2619 | 0.919 | 4.89 (cap 5.0) | 3-5: 1.0, 6-10: 0.289 / 6-10: 0.871 |

All three are over-confident. Abstaining when any stage is below its fitted threshold, on the play set:

| target error | acts on | accuracy when acting | errors set aside | right answers set aside |
| --- | --- | --- | --- | --- |
| 10% | 179 | 0.944 | 0 | 0 |
| 5% | 83 | 0.940 | 5 | 91 |
| 2% | 7 | 1.000 | 10 | 162 |

Thresholds fitted on generated lines do not transfer to real play. As a ranking, confidence helps a
little (`risk_coverage.py`): the least sure 10% of play lines hold 4 of the 10 errors; leaving them
out reads 0.963.

## 3. The errors

7 of 10 are requests answered with nothing: SIT x2, FOLLOW, DANCE, EAT ("You should eat too"), KISS
("Love you! *kiss*"), and "I need to cross the lake" read as beyond her. 3 are wrong actions, at
0.82 to 0.97: GUARD, BATH ("I'm going to take a bath"), GIVE_ITEM for the cake.

## 4. Escalating to the reply LLM

`llm_choice.py` asks DeepSeek V4.1 Flash (the mod's provider, NanoGPT) to choose for each play line:
the line alone, no conversation; the 13 labelling rules condensed with our own examples (checked
below 0.7 similarity to every play line); all 47 skills, NONE and BEYOND; JSON, temperature 0;
anything invalid is NONE. Written once, not tuned on the play set. 196 calls, no errors or invalid
answers; median 1.57 s, 90th percentile 2.41 s, about 970 prompt tokens.

| pipeline | escalated | play set | fixed | broke |
| --- | --- | --- | --- | --- |
| v14 today | 0 | 169/179 = 0.944 | | |
| DeepSeek on every line | 179 | 165/179 = 0.922 | 8 | 12 |
| gate and router disagree | 26 | **173/179 = 0.966** | 5 | 1 |
| ... or the least sure 10% | 32 | 173/179 = 0.966 | 5 | 1 |
| ... or "nothing" but the router saw a request (>= 0.05) | 37 | 173/179 = 0.966 | 6 | 2 |
| same, DeepSeek accepted only within the router's top 2 groups | 37 | 173/179 = 0.966 | 6 | 2 |
| two stages (ADR 024): router and skills disagree | 26 | 170/179 = 0.950 | 3 | 2 |
| two stages, or the least sure 20% (cut picked on the play set) | 44 | 173/179 = 0.966 | 7 | 3 |

- Fixed by escalating on gate/router disagreement (26 lines): both SIT lines, "...follow me",
  "You should Eat too", "Love you! *kiss*". Broke: "this fish sucks, I cant eat that" -> COOK (one
  of Zeh's lines). The wider triggers add "let's dance my friend!" and break "after that you con go
  back to your swanp..." -> GO_HOME.
- DeepSeek alone over-acts: hints and scenes become tasks ("this fish sucks, I cant eat that" ->
  COOK, "*we enter the bath*..." -> BATH, "Itadakimasu!" -> SHARE_MEAL).
- Without the gate (two stages, 169/179 by itself) "follow me" and "you should eat too" are already
  right: the gate hears them as talk, the router and skills read them right. Its own misses are mostly
  not disagreements: router/skills disagreement fixes both SIT lines and the KISS and breaks two
  ("...back to your swanp" -> GO_HOME, "Itadakimasu!" -> SHARE_MEAL), 170/179.
- Of the 26 gate/router disagreements, 14 are the gate seeing a request and the router talk, 12 the
  gate seeing talk (11) or beyond her (1) and the router a request; the fixes come from both ways.
- On the 3,000 generated lines the gate and router disagree on 92 (3.1%).
- With the `wording-v15` labels (two wood lines relabelled) every row is one lower, same gains.

## Re-running

From a checkout of `main` (v14 wording); the environment is `~/Projects/plastic-memories/models/.venv`:

```bash
PY=~/Projects/plastic-memories/models/.venv/bin/python
cd train && $PY ../benchmarks/escalation/sequence_parity.py
cd train && $PY ../benchmarks/escalation/stage_probs.py 3000        # ~4.5 min
cd train && $PY ../benchmarks/escalation/llm_choice.py              # calls the provider
cd benchmarks/escalation && $PY -I abstain_bench.py   # then risk_coverage, escalation,
                                                      # score_escalation, two_stage_escalation, buckets
```

`llm_choice.py` reads the provider and key from the mod's test instance config and never prints it.
