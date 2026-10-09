# Results

Every measured model or pipeline, newest first. "Play set" is `data/play-eval.jsonl` (real lines,
arguable ones left out); its size grows as playtests add lines, so compare only rows measured on the
same size. "Held-out" is the built pool's held-out phrasings.

## Play set

| date | pipeline | lines | all | lohrel | zeh | talk | request | unseen | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-10-09 | experiment: the embedding alone, EmbeddingGemma 2 (no decision model) | 180 | 0.650 | | | 0.420 | 0.870 | | closest seed lines win; cannot tell talk from a request (talk column includes beyond her); benchmarks/embedding-alone.md |
| 2026-10-09 | experiment: router, then EmbeddingGemma 2 keeps 6 of the router's branch, then skills (v14 models) | 180 | 0.956 | | | 0.976 | 0.937 | | the user's three steps; never below the two stages with a good embedder; benchmarks/shortlist-experiment.md |
| 2026-10-09 | experiment: router, then multilingual-e5-small keeps 3 of the router's branch, then skills (v14 models) | 180 | 0.961 | | | 0.976 | 0.947 | | best of 48 variants, chosen on the play set itself (optimistic): fixes the cake in the chest, "how tall are you?" (SHOW_MOOD, retired in v15 anyway) and "kill him" (by luck: the search left DEFEND_ME out) |
| 2026-10-09 | two stages, v15 shape: route-v4 + clean-56m-v14 | 180 | 0.944 | | | 0.965 | 0.926 | | baseline for the shortlist experiment; play set with two relabels (wood is FETCH_ITEM, "here I found a tree" is NONE) |
| 2026-10-09 | hybrid as shipped: coarse-v7 + route-v4 + clean-56m-v14 | 180 | 0.944 | | | 0.976 | 0.916 | | same lines |
| 2026-09-25 | same, in the mod (HybridPlayParityTest) | 179 | 0.950 | 0.954 | 0.929 | 0.976 | 0.924 | | the shipped v12 reads 0.911 there |
| 2026-09-25 | hybrid: coarse-v7 + route-v4 + clean-56m-v14 | 179 | 0.944 | 0.947 | 0.929 | 0.964 | 0.924 | 0.940 | **shipped**: the old gate with the new router and skills; still missed: "I'm going to take a bath" → BATH, "you should eat too" → talk, "Love you! *kiss*" → talk |
| 2026-09-25 | hybrid: coarse-v8 + route-v4 + clean-56m-v14 | 179 | 0.933 | 0.940 | 0.893 | 0.952 | 0.913 | 0.929 | all new; gate v8 loses "follow me dude" and others |
| 2026-09-25 | hybrid: coarse-v8 + route-v2 + clean-56m-v14 | 179 | 0.894 | 0.894 | 0.893 | 0.893 | 0.891 | 0.887 | |
| 2026-09-25 | hybrid: coarse-v8 + route-v4 + clean-56m-v12 | 179 | 0.899 | 0.901 | 0.893 | 0.929 | 0.870 | 0.893 | |
| 2026-09-25 | hybrid: coarse-v7 + route-v2 + clean-56m-v12 (shipped until v14) | 179 | 0.899 | 0.887 | 0.964 | 0.917 | 0.880 | | baseline after 17 more playtest lines; "*I hug her*" and "*I kiss her*" relabelled HUG and KISS (the user's intent) |
| 2026-09-25 | hybrid: coarse-v7 + route-v3 + clean-56m-v12 | 160 | 0.938 | 0.932 | 0.964 | 0.937 | 0.936 | 0.933 | router v3 alone: +1 line |
| 2026-09-25 | hybrid: coarse-v7 + route-v3 + clean-56m-v13 | 160 | 0.931 | 0.939 | 0.893 | 0.937 | 0.923 | 0.926 | skills v13 loses two of Zeh's lines: not shipped |
| 2026-09-25 | hybrid: coarse-v7 + route-v2 + clean-56m-v13 | 160 | 0.925 | 0.932 | 0.893 | 0.949 | 0.897 | 0.919 | |
| 2026-09-24 | hybrid: coarse-v7 + route-v2 + clean-56m-v12 | 160 | 0.931 | 0.924 | 0.964 | 0.937 | 0.923 | 0.926 | baseline after adding 18 lines from the 2026-09-24 playtest |
| 2026-09-24 | same, in the mod (HybridPlayParityTest) | 142 | 0.952 | | | 0.962 | 0.938 | | unsure skill reading counts as nothing |
| 2026-09-24 | hybrid: coarse-v7 + route-v2 + clean-56m-v12 | 146 | 0.938 | 0.932 | 0.964 | 0.936 | 0.938 | 0.933 | **shipped** (mod commit 8bacc3c) |
| 2026-09-24 | three stages: coarse-v7 + group-v3 + clean-56m-v12 | 146 | 0.925 | | | | | | best at choosing the group within a category |
| 2026-09-24 | router alone: route-v2 + clean-56m-v12 | 146 | 0.918 | | | | | | best at telling talk from a request |
| 2026-09-23 | two stages: coarse-v4 + clean-56m-v9 | 146 | 0.890 | | | | | | the baseline to beat; 0.910 before beyond-her lines were scored as "do nothing" |
| 2026-09-23 | category first vs skills alone | | 0.93 vs 0.85 | | | | | | a first stage stops the wrong skill stealing the answer (ADR 014) |

## Held-out phrasings (single skill model, before the cascade)

| model | size int8 | our skills | MASSIVE | CPU/question (4 threads) |
| --- | --- | --- | --- | --- |
| Laya multilingual (teacher, 307M) | 323 MB | 0.820 | 0.566 | ~100 ms |
| mmBERT-small fine-tuned (140M) | 142 MB | 0.824* | 0.978* | 37 ms |
| + factorised embeddings (75M) | 76 MB | 0.792 | 0.961 | 40 ms |
| + 12 layers (56M) | 57 MB | 0.792 | 0.969 | 21 ms |
| + narration and contrastive seeds | 57 MB | 0.910 | 0.965 | 21 ms |
| from scratch, no pretraining (42M) | 42 MB | 0.307 | 0.847 | ~5 ms |

\* measured before the leakage fixes; the others are on the clean split.

Findings worth keeping:

- Pretraining is what matters: a from-scratch student learns the task but not the language.
- The 256k-token vocabulary compresses almost for free; cutting layers is what costs accuracy.
- Data beats architecture: the same 56M model went from 0.792 to 0.910 on seed phrasings alone,
  after play showed it reading "i'm giving food to the orphans" as an order to cook. Seeds come in
  three kinds, all needed: a request, the player narrating the same words about themselves, and
  narration followed by a request.
- Errors multiply across stages (three at 0.95 make 0.86); the hybrid wins because each model does
  only the step it is best at.
- Weakest languages as of the single model: German 0.892, Russian 0.750 (single machine
  translations of the English seeds); more phrasings per language is the next gain there.

## Model versions

| folder | stage | recipe | what changed |
| --- | --- | --- | --- |
| coarse-v8, route-v4, clean-56m-v14 | gate, router, skills | recipes/v14-gate-v8-route-v4.sh | +20 lines for each of the 47 skills and 39 "nothing asked" lines, written after all 162 of the user's own chat lines (dialogues_lohrel.py) |
| clean-56m-v13, route-v3 | skills, router | recipes/v13-route-v3.sh | +10 CHOP lines ("cut it down" at a tree), +10 FOLLOW lines (following the player home) |
| coarse-v7, route-v2, group-v3, clean-56m-v12 | all | recipes/v12-gate-v7-route-v2-group-v3.sh | +30% hand-written lines (dialogues_more.py); 47 skills in 12 groups |
| coarse-v6, group-v1, clean-56m-v11 | all | recipes/v11-cascade-coarse-v6-group-v1.sh | first three-stage cascade; beyond her as a gate answer |
| route-v1, group-v2 | router, groups | (recipe not kept) | first router; second group model |
| coarse-v5, clean-56m-v10 | gate, skills | recipes/v10-skills-coarse-v5.sh | |
| coarse-v4 | gate | recipes/coarse-v4.sh | |
| coarse-v3, clean-56m-v9 | gate, skills | recipes/v9-skills-coarse-v3.sh | |
