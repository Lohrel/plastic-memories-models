# Plastic Memories decision model

Training project for the mod's decision model (ADR 010). Not part of the mod: the mod only ships the
exported ONNX file and loads it from Java.

## What it produces

A model that answers typed questions about a player's message — which skill is being asked for, and
in what spirit — in 100+ languages, in about 20 ms on a CPU.

## Results (held-out phrasings, no leakage)

| model | size int8 | our skills | MASSIVE | CPU/question (4 threads) |
| --- | --- | --- | --- | --- |
| Laya multilingual (teacher, 307M) | 323 MB | 0.820 | 0.566 | ~100 ms |
| mmBERT-small fine-tuned (140M) | 142 MB | 0.824* | 0.978* | 37 ms |
| + factorised embeddings (75M) | 76 MB | 0.792 | 0.961 | 40 ms |
| + 12 layers (56M) | 57 MB | 0.792 | 0.969 | 21 ms |
| **+ narration and contrastive seeds <- shipped** | **57 MB** | **0.910** | **0.965** | **21 ms** |
| from scratch, no pretraining (42M) | 42 MB | 0.307 | 0.847 | ~5 ms |

\* measured before the leakage fixes; the others are on the clean split.

Three findings worth keeping. Pretraining is what matters: a from-scratch student learns the task
but not the language. The 256k-token vocabulary compresses almost for free, so every language
survives at a third of the size, and cutting layers is what costs accuracy. And the last row is
data, not architecture -- the same 56M model went from 0.792 to 0.910 purely on seed phrasings,
after play showed it reading "i'm giving food to the orphans" as an order to cook.

Weakest spots as shipped: German 0.892 and Russian 0.750 against Portuguese 0.979 and Chinese 1.000.
The seeds for those languages are machine translations of the English ones, and single translations
at that, so the next gain is more phrasings per language rather than a bigger model.

## Recipe

```bash
uv venv --python 3.12 .venv && . .venv/bin/activate
uv pip install torch transformers datasets laya onnx onnxruntime

cd train
python build_data.py --massive-per-locale 8000 --out ../data/pool.jsonl   # MASSIVE + translated seeds
python split.py ../data/pool.jsonl ../data/train.jsonl ../data/eval.jsonl 19
python train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --out ../clean-56m
python export_student.py --checkpoint ../clean-56m/model.pt --out ../clean-56m   # ONNX + int8 + timings
```

Then record the fixture the mod checks itself against:

```bash
python record_golden.py --model ../clean-56m-v4/model-int8.onnx \
    --out ".../Plastic Memories Project/src/test/resources/decision/golden.json"
```

`catalogue.py` holds the skill list and its seed phrasings, and must match `docs/SKILLS.md` in the
mod, because the criteria text is what the model reads as its options. Its seeds come in three
kinds, and all three are needed: a request ("cook me a stew"), the player narrating the same words
about themselves ("i'm cooking a stew for my family"), and narration followed by a request ("i'm
hungry, cook me a stew"). Train on the first two alone and the model learns that any sentence
starting with "i'm" asks for nothing.

## Licences

MASSIVE is CC-BY-4.0, mmBERT and Laya are Apache 2.0.
