# Training data

The models are only as good as what they are shown. This is how the data is made, what was found
wrong with it, what changed in each version, and how every model is measured. Results per version
are in RESULTS.md; full reports per model in benchmarks/.

## How a model's data is made

1. **Lines.** Each skill's lines come from `catalogue.py`, which gathers:
   - hand-written lines in both players' styles: `dialogues.py`, `dialogues_more.py`,
     `dialogues_lohrel.py` (20+ per skill, written after the user's 162 chat lines),
     `dialogues_contrast.py` (near-miss pairs);
   - the activities of `dialogues_actor.py`, asked of her (and, in NONE, told as the player's own plan);
   - generated lines (`roleplay.py`): a request core wrapped the way players write, with a name, a
     greeting, a reason, an asterisk scene, typos.

   "Nothing asked" (NONE) is roleplay talk, hints, questions and the player's own doings;
   `BEYOND` is requests for what no villager could do.
2. **Languages.** Every English line is machine-translated (NLLB-200) into pt, es, fr, de, ru, zh
   and ja, and MASSIVE (Amazon's assistant commands, 60 intents) adds real multilingual utterances.
3. **Options.** Each line becomes an example: the line, a set of described options, the right one.
   For the skill model, most examples show exactly what the mod shows, the line's group and
   "nothing"; the rest show random others. A NONE line is shown beside the group it tempts
   (`mine_negatives.py`).
4. **Split.** A fifth of the distinct English lines, with all their translations, is held out.
5. **Stages.** `build_gate_data.py` and `build_route_data.py` relabel the pool for the gate (5
   categories) and the router (12 groups, talk, beyond her), repeating our own rows five times
   against MASSIVE's once.
6. **Train, export, pack.** `train_small.py` (mmBERT-small, 6 or 12 layers), `export_student.py`
   (int8 ONNX), `pack_model.sh` (the mod's bundle). One script per run in `recipes/`.

## Rules for the data

- **The play set is the ruler and never training data.** No script reads `data/play-eval.jsonl`.
  New lines are checked against it (difflib, normalised) and reworded when close to a line of the
  same label; below about 0.6 similarity is fine, and short generic frames ("can you ... for me?")
  are allowed up to about 0.7.
- **Labels mean what the player means.** A hug or kiss narrated at her ("*I hug her*") is one she
  returns (HUG, KISS); the player telling what they themselves do is nothing asked (ADR 023 in the mod).
- **A wording is judged only after training on it.** Rewording options on a trained model moves a line
  or two at most (`wording_lab.py`); the models read the words they learned.

## Audit, 2026-09-25

Measured on the v14 pool (137,192 rows):

- **Sources:** 66,008 skill rows, 64,000 MASSIVE, 5,808 NONE, 1,376 BEYOND; our rows are 9,149
  English lines × 8 languages. English lines average 7.8 words, as the play set does.
- **Talk underweighted at the first two stages.** Our own requests were repeated five times, our own
  talk once: the gate's pool was 89% requests (WORK 159,040, COMPANY 109,040, AFFECTION 72,240) and
  11% talk (42,832), where play is half talk. The router's pool the same. To be fixed in v15.
- **Hard negatives missing for talk.** A NONE line shown with a group was shown with a random one, so
  "I'll wash up in the river" met BATH about one time in twelve. The model rarely had to refuse the
  skill a line looks like, which is the mistake play showed. To be fixed in v15 (mined).
- **Only half the skill examples looked like the mod's options.** To be raised to 70% in v15.
- **No sentence under two labels**; the near-identical pairs across labels are minimal pairs, which
  help. The confusions are in what the options mean, not in contradictory data.
- **Held-out confusions (v14):** skills within the right group 0.936, router 0.975. Most confused:
  FOLLOW/WAIT/STOP, SIT → SLEEP, LOOK_THERE ↔ FACE_PLAYER, GIVE_FOOD → EAT, hugs, kisses and
  sharing read as nothing. Contrast pairs for each planned for v15.
- **Generated reasons are few and generic** (14, used for every skill: "take a seat, look at the state
  of me"). Harmless: they teach that a reason says nothing. The player's own asterisk scenes were
  only in hand-written lines; generated lines carry them from v15.
- **Options had no word for who acts** (fixed with v15's wording, ADR 023): every request read "the
  player wants ...", and only the last stage's NONE covered the player's own doings.

Ideas not taken yet: hard negatives mined for requests too (the router's runner-up group); a
bi-encoder (options embedded once, as CLM does) to fold three models into one, which may lose fine
distinctions; more phrasings per language for German and Russian.

## What changed, version by version

| version | data change | result on the play set |
| --- | --- | --- |
| v12 | +30% hand-written lines (dialogues_more.py) | 0.938 on 146 lines |
| v13 | +10 CHOP "cut it down", +10 FOLLOW home | not shipped: the skills model lost two of Zeh's lines |
| v14 | +20 lines per skill in the user's style, 39 talk contrasts (dialogues_lohrel.py) | 0.950 on 179 (was 0.911); shipped with the old gate |
| v15 | planned, not trained: who-acts wording; actor pairs (dialogues_actor.py); SHOW_MOOD folded into NONE, SHARE_MEAL into EAT; talk weighted like requests; mined hard negatives; 70% mod-shaped; contrast pairs (dialogues_contrast.py); scenes; gift wording. Under review line by line before any training (a first run was stopped unfinished). | |

## Measuring a model

`python benchmark.py --name <v> --gate <dir> --route <dir> --skills <dir> [--eval <split> | none]`
writes `benchmarks/<v>.md`:

- the play set by bucket (all, per player, talk, request, unseen), scored as the mod scores it
  (beyond her and nothing asked both count as doing nothing), and every line still read wrong
  with what each stage read;
- the lines play showed stubborn, one by one;
- held-out training lines: the skills model within the right group and the router, with their top
  confusions. The split is rebuilt with each pool, so these compare versions only roughly.

In the mod, `HybridPlayParityTest` must agree with the play-set score, and `CatalogueContractTest`
with the wording (`export_catalogue.py`).
