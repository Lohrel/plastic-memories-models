# Agent Instructions

This private repository makes and measures the decision models that the Plastic Memories mod ships
(the mod is the public repository `Lohrel/plastic-memories`). The owner's own play lines live here.

## Read first

Before changing data, recipes or scripts, read `README.md`, `DATA.md`, `LABELS.md`, `PROMPTS.md`,
`REVIEW.md` and the latest rows of `RESULTS.md`.

## Data

- Real play lines (`data/play-eval.jsonl`, the owner's and friends' logs) are the ruler. Never copy
  them, or near copies of them, into training data.
- Labels follow `LABELS.md`; prompt wording follows `PROMPTS.md`. Change either only with the owner.
- Recorded play becomes data only through `train/recordings_review.py`, with the owner's labels.
- The next model version is trained once, after the data review is finished and the owner agrees.
  Do not start a training run on your own.
- Never delete, filter or redact play logs, recordings or private memories, here or in the game
  instances. They are training data.

## Branches, commits and merging

- `main` holds what is finished: data and reports the owner has accepted, and the scripts that made them.
- One branch per change, started from `main`, named `<area>/<short-name>`: `data/`, `train/`,
  `bench/`, `exp/`, `tools/`, `docs/`. For example `data/fetch-phrasings`, `bench/moonshine-base`.
  A branch is a change, never a category.
- Keep branches short. Stack at most one deep: if a change needs another unmerged change, propose
  merging that one first instead of building on top of it.
- `exp/` branches may stay unmerged forever. Their findings are merged as a report.
- Push branches to `origin` as you work, so nothing exists only on one computer.
- Merging into `main`, pushing `main`, and creating, moving or deleting tags need the owner's
  permission, every time.
- Merge without squashing, never rewrite the history of `main`, and delete a branch (locally and on
  `origin`) once it is merged.
- Commit as `Lohrel <Lohrel@users.noreply.github.com>` (set in this repository's config).

## Where things go

- A measurement: a report in `benchmarks/<topic>.md`, plus a row in `RESULTS.md`. The scripts that
  produced it are committed next to it (as in `benchmarks/escalation/`), never left outside the repository.
- Research that is not about the decision models (speech to text, text to speech, embedding models):
  `research/<topic>/`, with the report and its scripts.
- Never commit checkpoints, ONNX exports, packs, built data pools, native libraries or audio. They are
  large and `.gitignore` covers them; they are rebuilt by `recipes/`.
- Checkpoints and exports live in `~/Projects/plastic-memories/store/checkpoints/`, reached from here
  through the `checkpoints` link (scripts use `../checkpoints/<name>` from `train/`). Packed bundles
  go to `store/bundles/`.
- Throwaway checks stay outside the repository and are never cited as results.

## Verification before completion

- Run every test script: `cd train && for t in test_*.py; do ../.venv/bin/python "$t"; done`
  (plain scripts, no pytest; set `HF_HUB_OFFLINE=1` to stay off the network).
- A result is reported with the exact models, data and command that produced it.
- Report only what was actually run.
