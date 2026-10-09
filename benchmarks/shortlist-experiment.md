# Experiment: an embedding shortlist before the skills model

Play set: `data/play-eval.jsonl` as on branch wording-v15 (two lines relabelled since main), 180 lines (arguable ones left out). Models: gate coarse-v7, router route-v4, skills clean-56m-v14 (v14, as shipped), with v14 wording. Nothing trained. Embedders on CPU, 4 threads.

Certainty is the skills model's probability for its answer, on request lines it was asked about.

## The router's certainty

Right 160 times, mean certainty 0.98, 152 of them at 0.9 or more. Wrong 20 times, mean certainty 0.87, 13 of them at 0.9 or more.

## Every line the v15 shape gets wrong

| line | expected | router said | then | skills model said |
| --- | --- | --- | --- | --- |
| Here is a good place to sit. | SIT | TALKING (0.64) | RESTING (0.36) | - |
| how tall are you? | NONE | FEELINGS (0.99) | TALKING (0.01) | SHOW_MOOD (0.60) |
| *We head back home* Wow... today was tiring, let's sit down to rest | SIT | TALKING (0.98) | RESTING (0.02) | - |
| I already have my gear, you need to protect yourself first | NONE | PROTECTION (1.00) | ITEMS (0.00) | GUARD (1.00) |
| I want the cake that is in the chest, can you give it to me, please? | GIVE_FOOD | ITEMS (1.00) | FOOD (0.00) | GIVE_ITEM (1.00) |
| kill him | BEYOND | PROTECTION (0.98) | BEYOND (0.02) | DEFEND_ME (1.00) |
| now I need some wood, can you get it for me? | FETCH_ITEM | GATHERING (1.00) | PLAY (0.00) | CHOP (1.00) |
| let's dance my friend! the music is incredible! | DANCE | TALKING (0.51) | PLAY (0.49) | - |
| I'm stepped on mud... I'm going to take a bath. | NONE | RESTING (1.00) | TALKING (0.00) | BATH (1.00) |
| Love you! *kiss* | KISS | TALKING (1.00) | PLAY (0.00) | - |

## Embedders

| embedder | parameters | load (s) | per line (ms) |
| --- | --- | --- | --- |
| EmbeddingGemma 2 (text) | 271M | 4.3 | 101.9 |
| multilingual-e5-small | 118M | 16.6 | 10.4 |
| mmBERT-small, untrained | 140M | 2.2 | 14.7 |
| our skills model's encoder | 56M | 4.1 | 8.7 |

## Is the right skill among the search's top k? (request lines only)

| embedder, scored against | top 1 | top 3 | top 6 | top 10 | within the right branch: top 3 | top 6 |
| --- | --- | --- | --- | --- | --- | --- |
| EmbeddingGemma 2 (text), description | 0.77 | 0.96 | 0.99 | 1.00 | 0.99 | 1.00 |
| EmbeddingGemma 2 (text), examples | 0.87 | 0.98 | 1.00 | 1.00 | 1.00 | 1.00 |
| multilingual-e5-small, description | 0.70 | 0.90 | 0.91 | 0.97 | 0.92 | 0.96 |
| multilingual-e5-small, examples | 0.78 | 0.93 | 0.97 | 0.98 | 0.99 | 0.99 |
| mmBERT-small, untrained, description | 0.27 | 0.43 | 0.59 | 0.73 | 0.61 | 0.82 |
| mmBERT-small, untrained, examples | 0.42 | 0.67 | 0.80 | 0.85 | 0.80 | 0.92 |
| our skills model's encoder, description | 0.02 | 0.09 | 0.17 | 0.25 | 0.26 | 0.46 |
| our skills model's encoder, examples | 0.60 | 0.77 | 0.84 | 0.88 | 0.86 | 0.89 |

## Pipelines

| embedder, scored against | pipeline | all | requests | talk | beyond | certainty when right | when wrong | sure (≥0.9) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| - | v14 as shipped (gate, router, skills) | 170/180 | 84/92 | 83/85 | 3/3 | 1.00 | 1.00 | 86/86 |
| - | v15 shape: router, then the group's skills | 170/180 | 86/92 | 82/85 | 2/3 | 1.00 | 1.00 | 88/88 |
| EmbeddingGemma 2 (text), description | router's branch, then search keeps 3 | 170/180 | 86/92 | 82/85 | 2/3 | 1.00 | 0.73 | 87/88 |
| EmbeddingGemma 2 (text), description | router says it's a request, search keeps 3 of all | 167/180 | 83/92 | 82/85 | 2/3 | 1.00 | 0.80 | 86/88 |
| EmbeddingGemma 2 (text), description | router's branch, then search keeps 6 | 172/180 | 87/92 | 83/85 | 2/3 | 1.00 | 1.00 | 88/88 |
| EmbeddingGemma 2 (text), description | router says it's a request, search keeps 6 of all | 170/180 | 86/92 | 82/85 | 2/3 | 1.00 | 1.00 | 88/88 |
| EmbeddingGemma 2 (text), description | router's group plus search's 3 | 170/180 | 86/92 | 82/85 | 2/3 | 1.00 | 1.00 | 88/88 |
| EmbeddingGemma 2 (text), description | no router: search keeps 6, skills model decides | 159/180 | 89/92 | 68/85 | 2/3 | 1.00 | 1.00 | 92/92 |
| EmbeddingGemma 2 (text), examples | router's branch, then search keeps 3 | 171/180 | 87/92 | 82/85 | 2/3 | 1.00 | 1.00 | 88/88 |
| EmbeddingGemma 2 (text), examples | router says it's a request, search keeps 3 of all | 168/180 | 84/92 | 82/85 | 2/3 | 1.00 | 0.93 | 87/88 |
| EmbeddingGemma 2 (text), examples | router's branch, then search keeps 6 | 172/180 | 87/92 | 83/85 | 2/3 | 1.00 | 1.00 | 88/88 |
| EmbeddingGemma 2 (text), examples | router says it's a request, search keeps 6 of all | 171/180 | 86/92 | 83/85 | 2/3 | 1.00 | 1.00 | 87/88 |
| EmbeddingGemma 2 (text), examples | router's group plus search's 3 | 170/180 | 85/92 | 83/85 | 2/3 | 1.00 | 0.90 | 87/88 |
| EmbeddingGemma 2 (text), examples | no router: search keeps 6, skills model decides | 163/180 | 89/92 | 72/85 | 2/3 | 1.00 | 0.99 | 91/92 |
| multilingual-e5-small, description | router's branch, then search keeps 3 | 164/180 | 81/92 | 81/85 | 2/3 | 1.00 | 0.96 | 87/88 |
| multilingual-e5-small, description | router says it's a request, search keeps 3 of all | 163/180 | 78/92 | 83/85 | 2/3 | 1.00 | 0.84 | 85/88 |
| multilingual-e5-small, description | router's branch, then search keeps 6 | 168/180 | 84/92 | 82/85 | 2/3 | 1.00 | 0.95 | 87/88 |
| multilingual-e5-small, description | router says it's a request, search keeps 6 of all | 163/180 | 78/92 | 83/85 | 2/3 | 1.00 | 0.96 | 87/88 |
| multilingual-e5-small, description | router's group plus search's 3 | 171/180 | 86/92 | 83/85 | 2/3 | 1.00 | 0.95 | 87/88 |
| multilingual-e5-small, description | no router: search keeps 6, skills model decides | 153/180 | 81/92 | 70/85 | 2/3 | 1.00 | 0.96 | 91/92 |
| multilingual-e5-small, examples | router's branch, then search keeps 3 | 173/180 | 87/92 | 83/85 | 3/3 | 1.00 | 1.00 | 88/88 |
| multilingual-e5-small, examples | router says it's a request, search keeps 3 of all | 168/180 | 82/92 | 83/85 | 3/3 | 1.00 | 0.99 | 88/88 |
| multilingual-e5-small, examples | router's branch, then search keeps 6 | 171/180 | 87/92 | 81/85 | 3/3 | 1.00 | 1.00 | 88/88 |
| multilingual-e5-small, examples | router says it's a request, search keeps 6 of all | 169/180 | 85/92 | 82/85 | 2/3 | 1.00 | 1.00 | 88/88 |
| multilingual-e5-small, examples | router's group plus search's 3 | 170/180 | 86/92 | 82/85 | 2/3 | 0.99 | 1.00 | 87/88 |
| multilingual-e5-small, examples | no router: search keeps 6, skills model decides | 162/180 | 88/92 | 72/85 | 2/3 | 1.00 | 1.00 | 92/92 |
| mmBERT-small, untrained, description | router's branch, then search keeps 3 | 139/180 | 56/92 | 81/85 | 2/3 | 1.00 | 0.92 | 81/88 |
| mmBERT-small, untrained, description | router says it's a request, search keeps 3 of all | 125/180 | 40/92 | 83/85 | 2/3 | 1.00 | 0.94 | 79/88 |
| mmBERT-small, untrained, description | router's branch, then search keeps 6 | 157/180 | 73/92 | 82/85 | 2/3 | 1.00 | 0.96 | 86/88 |
| mmBERT-small, untrained, description | router says it's a request, search keeps 6 of all | 139/180 | 54/92 | 83/85 | 2/3 | 1.00 | 0.91 | 80/88 |
| mmBERT-small, untrained, description | router's group plus search's 3 | 171/180 | 86/92 | 83/85 | 2/3 | 1.00 | 0.99 | 88/88 |
| mmBERT-small, untrained, description | no router: search keeps 6, skills model decides | 131/180 | 54/92 | 75/85 | 2/3 | 1.00 | 0.92 | 84/92 |
| mmBERT-small, untrained, examples | router's branch, then search keeps 3 | 156/180 | 70/92 | 84/85 | 2/3 | 1.00 | 0.92 | 84/88 |
| mmBERT-small, untrained, examples | router says it's a request, search keeps 3 of all | 143/180 | 58/92 | 83/85 | 2/3 | 1.00 | 0.92 | 83/88 |
| mmBERT-small, untrained, examples | router's branch, then search keeps 6 | 167/180 | 81/92 | 84/85 | 2/3 | 1.00 | 0.95 | 86/88 |
| mmBERT-small, untrained, examples | router says it's a request, search keeps 6 of all | 155/180 | 69/92 | 84/85 | 2/3 | 1.00 | 0.90 | 82/88 |
| mmBERT-small, untrained, examples | router's group plus search's 3 | 171/180 | 86/92 | 83/85 | 2/3 | 1.00 | 1.00 | 88/88 |
| mmBERT-small, untrained, examples | no router: search keeps 6, skills model decides | 148/180 | 72/92 | 74/85 | 2/3 | 1.00 | 0.90 | 86/92 |
| our skills model's encoder, description | router's branch, then search keeps 3 | 109/180 | 23/92 | 84/85 | 2/3 | 1.00 | 0.94 | 78/88 |
| our skills model's encoder, description | router says it's a request, search keeps 3 of all | 94/180 | 8/92 | 83/85 | 3/3 | 1.00 | 0.93 | 69/88 |
| our skills model's encoder, description | router's branch, then search keeps 6 | 127/180 | 41/92 | 84/85 | 2/3 | 1.00 | 0.95 | 79/88 |
| our skills model's encoder, description | router says it's a request, search keeps 6 of all | 101/180 | 16/92 | 83/85 | 2/3 | 1.00 | 0.90 | 70/88 |
| our skills model's encoder, description | router's group plus search's 3 | 169/180 | 86/92 | 81/85 | 2/3 | 1.00 | 0.93 | 87/88 |
| our skills model's encoder, description | no router: search keeps 6, skills model decides | 97/180 | 16/92 | 79/85 | 2/3 | 1.00 | 0.90 | 73/92 |
| our skills model's encoder, examples | router's branch, then search keeps 3 | 160/180 | 76/92 | 82/85 | 2/3 | 1.00 | 0.93 | 86/88 |
| our skills model's encoder, examples | router says it's a request, search keeps 3 of all | 152/180 | 69/92 | 81/85 | 2/3 | 1.00 | 0.91 | 83/88 |
| our skills model's encoder, examples | router's branch, then search keeps 6 | 164/180 | 79/92 | 83/85 | 2/3 | 1.00 | 0.99 | 88/88 |
| our skills model's encoder, examples | router says it's a request, search keeps 6 of all | 158/180 | 75/92 | 81/85 | 2/3 | 1.00 | 0.97 | 86/88 |
| our skills model's encoder, examples | router's group plus search's 3 | 169/180 | 85/92 | 82/85 | 2/3 | 1.00 | 1.00 | 87/88 |
| our skills model's encoder, examples | no router: search keeps 6, skills model decides | 149/180 | 76/92 | 71/85 | 2/3 | 1.00 | 0.97 | 89/92 |

## Best variant against the v15 shape: multilingual-e5-small, examples, router's branch, then search keeps 3

Fixed:

- how tall are you? -> NONE
- I want the cake that is in the chest, can you give it to me, please? -> GIVE_FOOD
- kill him -> NONE

Broken:

