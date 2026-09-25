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
   Asterisk narration and speech are translated as separate pieces and put back together
   (`translate.py`); a translation that plainly lost the line (empty, cut short, rambling, the model's
   "- Não. - Não." junk, music notes for asterisks) is dropped, and the count per language printed.
3. **Options.** Each line becomes an example: the line, a set of described options, the right one.
   For the skill model, most examples (70%) show exactly what the mod shows, the line's group and
   "nothing"; the rest show random others. A line that asks nothing is shown, 70% of the time, beside
   the group it tempts, when a trained router gives that group 5% or more (`mine_negatives.py`); else
   beside a random group. A mining that covers under 95% of the current lines is refused as stale.
4. **Split.** A fifth of the generated English lines is held out with every translation of each
   (`split.py`), chosen by a hash of the English line so the gate, the router and the skills model
   hold out the same lines; a held-out text that training also has is not scored. Hand-written lines
   and the who-acts pairs are never held out: they are too few to spare, and the play set is the
   real measure. So the held-out score measures new wrappings (a name, a reason, a scene around a
   request) and new languages of known requests, not new phrasings: 95% of held-out lines (979 of 1,032) contain a
   trained line whole. Held-out scores from v15 on are not comparable with v14's, which leaked.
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
- **Specific lines from play are never training lines; generic phrases may be.** A line with content
  from the play logs (a story, a name, a particular request) is reworded out of the training data. A
  generic phrase anyone types ("follow me", "who are you") stays in training, and a play line that
  matches one at 0.85 or more is marked `seen`, so the "unseen" score stays honest. (2026-09-25: 11
  play-derived talk lines reworded; "Hug!" and "lets sit and watch the sky?" marked seen.)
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

### Independent review of the planned changes (2026-09-25)

Corrections to the audit above, and what else it found. Fixed since: the leaked play lines and
scenes (reworded), narration translation, the split, and the mined negatives' floor and mix (steps
2 to 4 above). The rest waits for the line-by-line review and the settings.

- **Play's misses are mostly requests read as nothing, not talk read as requests.** Of the shipped
  models' 9 misses on the play set, 6 are requests taken for talk (3 at the gate, 3 by the router's
  second opinion) and 2 talk taken for requests. The planned talk weighting (gate and router talk from
  11% to 18%) and talk hard negatives all push towards "nothing": the wrong way for the main error. The
  play set's own talk share (~47%) cannot be reached by repetition (our 1,129 talk lines would need
  ×28); generating more talk is the tool, if wanted.
- **Most mined hard negatives are noise.** Only 25% of talk lines have a tempting group above 1% for
  the router; the rest are near-zero argmaxes, which the plan would repeat in every variant, losing
  variety. A floor (≥ 5%) and a mix with random groups are needed.
- **Asterisk narration translates badly.** Lines with asterisks lose most of their content in
  translation 12.6% of the time (plain lines 2.3%); Japanese turns asterisks into ♪; 1,055 translated
  rows collide with another label's text ("ich habe nicht geschlafen." under 6 skills). Narration
  should be translated in pieces and bad translations dropped.
- **The split leaks across languages.** It holds out by text in each language separately: every
  held-out English line has a translation in training. The held-out scores (0.936, 0.975) are
  inflated, and step 4 above was wrong.
- **Two play lines marked unseen are in the training data** (from before this branch): "My favorite
  color is black" and "Evangelia, what is this village called?".
- **Six of the generated scenes copy play lines' own scenes** ("*Days later*", "*Back at home*", ...).
- **EAT has twice the lines of the skills it is confused with** (374, from the SHARE_MEAL fold).
- **Label nits:** "stop following me" (STOP) vs "don't follow me" (WAIT); "give me one of your flowers"
  (GIVE_ITEM) vs "give me a flower" (GIFT); generated contradictions ("come with me, i'll wait here").
- **Adding scenes shifted the random stream,** so every generated line changed: one version could not
  tell which change did what.

Ideas not taken yet: hard negatives mined for requests too (the router's runner-up group); a
bi-encoder (options embedded once, as CLM does) to fold three models into one, which may lose fine
distinctions; more phrasings per language for German and Russian.

### Narration translation, measured (2026-09-25)

All 1,295 English lines with asterisks, translated by NLLB-200 (600M) the old way (whole line) and the
new way (`translate.py`: pieces, then checks). The new way keeps the asterisks in every line it keeps.

| language | old: asterisks kept | old: music notes | new: lines dropped |
| --- | --- | --- | --- |
| pt | 153 (12%) | 1 | 19 (1.5%) |
| es | 586 (45%) | 0 | 6 |
| fr | 116 (9%) | 12 | 13 |
| de | 347 (27%) | 0 | 9 |
| ru | 778 (60%) | 0 | 21 |
| zh-CN | 6 (0.5%) | 0 | 5 |
| ja | 12 (1%) | 414 (32%) | 20 |

Found while measuring, and fixed: NLLB puts a subtitle dash before good Portuguese translations ("- Coletem
as batatas.") and music notes around Japanese narration, which are now stripped rather than the line
dropped; Chinese and Japanese are measured in characters per English word ("A while later", 稍后).
Left as NLLB's limit: words it does not know ("curtsy" as カッシー) and names it swaps ("Evangelia" as
ジュリア). A larger NLLB (1.3B) may do better; not tried.

## Settings for v15 (step 5, 2026-09-25)

Measured on the reviewed catalogue (8,028 request lines, 1,296 talk, 172 beyond, English and
Portuguese) with MASSIVE as in the v12 pool (64,000 rows, 33,896 of them chat-like, TALKING at the
router):

| router repeat (requests / talk) | requests | talk | beyond |
| --- | --- | --- | --- |
| ×5 / ×5 (kept) | 78% | 21% | 2% |
| ×3 / ×3 | 74% | 25% | 2% |
| ×2 / ×2 | 69% | 29% | 1% |

- **Talk share: kept at ×5, 21%.** The earlier audit compared all requests with talk; the router
  chooses one of 14 answers, and at 21% TALKING is already its largest, each request group about 6.5%.
  The play set is 47% talk, but its main error is requests read as nothing: more talk pushes the
  wrong way (the independent review's point).
- **MASSIVE: kept at 8,000 rows a language.** 8% of the router's rows; it teaches the skills model to
  read any option list, which matters more now it also answers gesture and item questions.
- **SHOW_MOOD's folded lines: a third** (decided with the user). At a skill's full count its one
  pattern ("tell me how you feel") was 172 of 1,271 talk lines, 14%; now 92 of 1,191.
- **Hard negatives for requests** (agreed with the user): `mine_negatives.py` now records, for every
  line, the group the router likes best after its own; a request is shown beside that group as well,
  30% of its mod-shaped examples (`SECOND_GROUP_SHARE`), as the mod shows two groups when the router is
  unsure. A trial with the v14 router (trained on the older wording, so an estimate): 351 of 7,896
  requests tempted at 5% or more, mostly the review's own lessons (FARM to GATHERING 183, harvesting
  having moved; ITEMS to GATHERING 75, "get me some stone"); talk 380 of 1,191 ("Do you sing?" to
  PLAY). The trial also found the miner could not write its output (numpy floats): fixed.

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
