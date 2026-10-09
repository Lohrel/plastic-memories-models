# Experiment: the embedding alone, no decision model

Each line goes to the skill, or to nothing asked, whose seed lines (40 a skill, 120 of talk) are closest: the mean of the three closest. Nothing trained.

| embedder | all | requests | talk and beyond | v15 shape wrong, this right | v15 shape right, this wrong |
| --- | --- | --- | --- | --- | --- |
| EmbeddingGemma 2 (text) | 117/180 | 80/92 | 37/88 | 3 | 56 |
| multilingual-e5-small | 91/180 | 72/92 | 19/88 | 4 | 83 |
| mmBERT-small, untrained | 45/180 | 37/92 | 8/88 | 3 | 128 |
| our skills model's encoder | 105/180 | 53/92 | 52/88 | 3 | 68 |
