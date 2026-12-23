# Plastic Memories — Decision Models

Training, data pipeline, and evaluation benchmarks for the local ONNX intent-routing models shipped by [Lohrel/plastic-memories](https://github.com/Lohrel/plastic-memories) (see [ADR 010](https://github.com/Lohrel/plastic-memories/blob/main/docs/decisions/010-decision-engine.md), [ADR 014](https://github.com/Lohrel/plastic-memories/blob/main/docs/decisions/014-outcome-first-cascade.md), and [ADR 028](https://github.com/Lohrel/plastic-memories/blob/main/docs/decisions/028-the-llm-chooses-when-the-models-disagree.md) in the mod repo).

The mod ships the exported int8 ONNX artifacts and runs them inside the JVM on the player's CPU; this repository produces and benchmarks those models.

---

## Why Small Local Classifiers Instead of LLM Tool Calling

Asking a general LLM to both pick in-game actions and roleplay replies made NPCs slow and caused false triggers on casual conversation. Instead, Plastic Memories runs a **3-stage distilled multilingual encoder cascade** locally (~60 ms on CPU, 8 trained languages) and escalates to the player's LLM **only when the gate and router disagree** (~15% of real player lines).

### Headline Results (179 Real Multiplayer Playtest Lines, Held Out)

| Pipeline | Accuracy (all) | Talk | Request | Unseen | Escalated to LLM |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full LLM alone (DeepSeek V4.1 Flash, line only) | 0.922 | 0.893 | 0.957 | 0.923 | 100% |
| Shipped `v14` local cascade (`coarse-v7` + `route-v4` + `clean-56m-v14`, Python) | 0.944 | 0.964 | 0.924 | 0.940 | 0% |
| Shipped `v14` inside Java mod (`HybridPlayParityTest`) | 0.950 | 0.976 | 0.924 | — | 0% |
| **`v14` cascade + LLM on gate/router disagreement (ADR 028)** | **0.966** | **0.952** | **0.978** | **0.964** | **14.5% (26/179)** |

Full version-by-version history and single-stage distillation ablations (307M teacher → 56M / 57 MB int8 student at 21 ms CPU) live in [RESULTS.md](RESULTS.md) and [benchmarks/abstain-and-llm-escalation.md](benchmarks/abstain-and-llm-escalation.md).

---

## Architecture: Three-Stage Hybrid Cascade

Each stage uses `mmBERT-small` (`jhu-clsp/mmBERT-small`) with factorised embeddings (128-dim) in [Laya](https://github.com/NandhaKishorM/laya)'s option-scoring format: the model reads the player's message alongside text descriptions of candidate options and scores a marker token per option.

| Stage | Shipped `v14` checkpoint | Reads the message against | Options | Layers | Size (int8 ONNX) |
| --- | --- | --- | ---: | ---: | ---: |
| Gate | `coarse-v7` | talk, beyond her, or 3 categories | 5 | 6 | ~45 MB |
| Router | `route-v4` | 12 skill groups, talk, beyond her | 14 | 6 | ~45 MB |
| Skills | `clean-56m-v14` | chosen group's skills + "nothing" | up to 16 | 12 | ~57 MB |

**How the mod combines them (ADR 014 + ADR 028):**
1. The **gate** reads whether the line is talk, beyond the NPC's abilities, or one of three broad categories.
2. The **router** selects among 12 skill groups (or talk / beyond). If gate and router disagree on whether anything was requested at all (~15% of real play lines), the mod escalates that single turn to the reply LLM for a bounded skill ID (ADR 028).
3. The **skills** model picks the exact skill within the chosen group (or top two groups when router confidence is below 0.6).

Skills, groups, and option wording live in `train/taxonomy.py` and `train/catalogue.py`. The mod's `CatalogueContractTest` enforces exact wording parity against exported JSON.

---

## Data & Evaluation Discipline

- **Real playtest set (`data/play-eval.jsonl`, tracked):** 196 real lines from actual multiplayer sessions (`lohrel` and `zeh`), hand-labelled (`arguable: true` lines excluded from headline scores). It is strictly an evaluation ruler—never training data:
  - No build script reads `data/play-eval.jsonl`.
  - New hand-written training seeds are checked with `difflib` against every play line to prevent leakage.
- **Hand-written & generated training seeds:** `train/dialogues*.py` and `train/roleplay.py` cover casual requests, roleplay narration, contrastive "talk that sounds like a request" pairs, and actor-disambiguation pairs, machine-translated into 8 languages (`translate.py`, NLLB-200) and mixed with Amazon's **MASSIVE** intent dataset (CC-BY-4.0).
- **Zero-leakage splits:** `train/split.py` holds out whole English phrasings along with all translations (`leaked texts` must be 0).

See [DATA.md](DATA.md) for the data pipeline, audit findings, and narration-translation benchmarks.

---

## Retraining

Each training run is captured as a reproducible script in `recipes/`. A full run (data pool + gate + router + skills) takes ~5 hours on a single RTX 3090.

```bash
uv venv --python 3.12 .venv && . .venv/bin/activate
uv pip install torch transformers datasets laya onnx onnxruntime
nohup bash recipes/v14-gate-v8-route-v4.sh > train.log 2>&1 &
```

Only retrain stages affected by a change: run `evaluate_cascade.py ... --verbose` to see which stage missed first (`CHOP via WORK GOING -> STOP` means the gate succeeded and the router missed).

---

## Measuring & Testing

Run the unit tests (plain Python scripts, no pytest):

```bash
cd train && for t in test_*.py; do HF_HUB_OFFLINE=1 ../.venv/bin/python "$t"; done
```

Score a cascade on the playtest set:

```bash
cd train
../.venv/bin/python evaluate_cascade.py \
    --coarse ../checkpoints/coarse-v7/model-int8.onnx \
    --route ../checkpoints/route-v4/model-int8.onnx --hybrid --second-opinion \
    --skills ../checkpoints/clean-56m-v14/model-int8.onnx
```

Generate a full benchmark report under `benchmarks/<name>.md` using `train/benchmark.py`. Disagreement escalation experiments live in `benchmarks/escalation/` (see [benchmarks/abstain-and-llm-escalation.md](benchmarks/abstain-and-llm-escalation.md)).

---

## Packing for the Mod

```bash
./pack_model.sh checkpoints/clean-56m-v14 checkpoints/coarse-v7 ../store/bundles/packs-v14 checkpoints/route-v4
cd ../mod
./gradlew bundledJar -PdecisionModelBundle=../store/bundles/packs-v14/bundle
```

Verify Java/Python parity with `HybridPlayParityTest` (`PLASTIC_MEMORIES_DECISION_MODEL` and `PLASTIC_MEMORIES_PLAY_SET`).

---

## Licences

- **MASSIVE:** CC-BY-4.0
- **mmBERT** and **Laya:** Apache 2.0
