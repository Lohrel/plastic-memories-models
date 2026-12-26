# Results

Every measured model or pipeline, newest first. "Play set" is `data/play-eval.jsonl` (real lines,
arguable ones left out); its size grows as playtests add lines, so compare only rows measured on the
same size. "Held-out" is the built pool's held-out phrasings.

## Play set

| date | pipeline | lines | all | lohrel | zeh | talk | request | unseen | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-26 | **v15 (Ettin 17m/32m/68m, EN-only, `Wo+scorer` fp32)** | 200 | **0.965** | **0.965** | 0.966 | 0.956 | **0.972** | **0.963** | **winner**: native ModernBERT (7L/10L/19L, 50k EN vocab, zero pruning/SVD); 139.8 MB total (incl. 3.6 MB tok), 68.6 ms/turn (4t), MASSIVE 0.955; benchmarks/v15.md |
| 2026-12-26 | v15 Ettin 32m/32m/68m (`Wo+scorer` fp32 on router) | 200 | 0.965 | 0.959 | **1.000** | 0.956 | 0.972 | 0.963 | 151.4 MB total, 76.3 ms/turn (4t); 29/29 on Zeh; benchmarks/v15-ettin-32-32-68.md |
| 2026-12-26 | v15 mmBERT-small baseline (6L/6L/12L, SVD 128, EN-only, 5 ep) | 200 | 0.915 | 0.918 | 0.897 | 0.956 | 0.881 | 0.909 | 182.5 MB total (incl. 34.4 MB tok), 50.5 ms/turn (4t), MASSIVE 0.936; benchmarks/v15-mmbert-baseline.md |
| 2026-11-26 | A: v14 hybrid, DeepSeek V4.1 Flash chooses when gate and router disagree (26 lines) | 179 | 0.966 | 0.980 | 0.893 | 0.952 | 0.978 | 0.964 | ADR 028 (accepted, this trigger); fixed SIT x2, FOLLOW, EAT, KISS; broke one of Zeh's lines ("this fish sucks" -> COOK); benchmarks/abstain-and-llm-escalation.md |
| 2026-11-26 | B: router + skills (no gate), DeepSeek when they disagree (26 lines) | 179 | 0.950 | 0.967 | 0.857 | 0.929 | 0.978 | 0.946 | with the least sure 20% too (44 lines, cut picked on the play set): 0.966 |
| 2026-11-26 | DeepSeek V4.1 Flash alone, the line only | 179 | 0.922 | 0.954 | 0.750 | 0.893 | 0.957 | 0.923 | over-acts on hints and scenes (COOK, BATH, SHARE_MEAL) |
| 2026-11-26 | v14 shipped, re-measured on Laya 0.5.5 | 179 | 0.944 | 0.947 | 0.929 | 0.964 | 0.924 | 0.940 | token sequences byte-identical to 0.3.6; fitted abstain thresholds do not transfer (5% target: acts on 83 at 0.940) |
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
- Native English ModernBERT (Ettin 17m/32m/68m, 50k vocab, no pruning, no SVD) beats pruned
  multilingual mmBERT-small on the same frozen EN v15 data by +5.0% on real play (193/200 vs
  183/200) while shrinking the total bundle by 42.7 MB (139.8 MB vs 182.5 MB; tokenizer drops from
  34.4 MB to 3.6 MB). Naive dynamic int8 (`QUInt8`) loses 5–6% on Ettin's narrow GeGLU `Wo`
  projections due to activation outliers; excluding only `Wo` and `scorer` (`--keep-fp32 Wo,scorer`)
  recovers 100% of fp32 accuracy (+11–15 MB).

## Model versions

| folder | stage | recipe | what changed |
| --- | --- | --- | --- |
| v15-ettin17-gate, v15-ettin32-route, v15-ettin68-skills | gate, router, skills | recipes/v15.sh | English-only native Ettin (7L/10L/19L, 50k vocab, `--keep-fp32 Wo,scorer` on gate/router); who-acts wording & actor pairs; WAVE/BOW/SHOW_MOOD folded into NONE, SHARE_MEAL into EAT; rule 7 cleanup; mined hard negatives; 70% mod-shaped; reviewed recordings + shower/seat/self-care contrasts |
| coarse-v8, route-v4, clean-56m-v14 | gate, router, skills | recipes/v14-gate-v8-route-v4.sh | +20 lines for each of the 47 skills and 39 "nothing asked" lines, written after all 162 of the user's own chat lines (dialogues_lohrel.py) |
| clean-56m-v13, route-v3 | skills, router | recipes/v13-route-v3.sh | +10 CHOP lines ("cut it down" at a tree), +10 FOLLOW lines (following the player home) |
| coarse-v7, route-v2, group-v3, clean-56m-v12 | all | recipes/v12-gate-v7-route-v2-group-v3.sh | +30% hand-written lines (dialogues_more.py); 47 skills in 12 groups |
| coarse-v6, group-v1, clean-56m-v11 | all | recipes/v11-cascade-coarse-v6-group-v1.sh | first three-stage cascade; beyond her as a gate answer |
| route-v1, group-v2 | router, groups | (recipe not kept) | first router; second group model |
| coarse-v5, clean-56m-v10 | gate, skills | recipes/v10-skills-coarse-v5.sh | |
| coarse-v4 | gate | recipes/coarse-v4.sh | |
| coarse-v3, clean-56m-v9 | gate, skills | recipes/v9-skills-coarse-v3.sh | |
