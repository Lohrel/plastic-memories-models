"""Experiment: does an embedding shortlist make the decision models surer and more often right?

The shipped v14 models (gate coarse-v7, router route-v4, skills clean-56m-v14) are run on the play set
in several pipelines, with and without an embedding model choosing which skills the skills model is
shown (Laya's own "shortlist" pattern, laya/shortlist.py). Nothing is trained, and the play set is
only measured on; k and the scoring are compared on the play set itself, so the best variant's numbers
are optimistic.

    ../.venv/bin/python experiment_shortlist.py --set ~/laya-spike/data/play-eval.jsonl
"""
import argparse
import collections
import json
import os
import random
import time
from pathlib import Path

import numpy as np
import onnxruntime
import psutil
import torch
from transformers import AutoModel, AutoTokenizer

import taxonomy
from build_route_data import ROUTES
from catalogue import SKILLS
from evaluate_cascade import ROUTE, STAGE1, STAGE3, probabilities

NOTHING = {"NONE": SKILLS["NONE"][0]}
SKILL_ORDER = list(taxonomy.GROUP_OF)
CATEGORY_OF = {skill: taxonomy.GROUPS[group][0] for skill, group in taxonomy.GROUP_OF.items()}
EXAMPLES_PER_SKILL = 40
THREADS = 4  # a player's computer, not this one


def mean_pool(model, tokenizer, texts, batch=64):
    out = []
    for start in range(0, len(texts), batch):
        encoded = tokenizer(texts[start:start + batch], padding=True, truncation=True, max_length=128,
                            return_tensors="pt")
        with torch.inference_mode():
            hidden = model(input_ids=encoded["input_ids"], attention_mask=encoded["attention_mask"]).last_hidden_state
        mask = encoded["attention_mask"].unsqueeze(-1).float()
        out.append(((hidden * mask).sum(1) / mask.sum(1).clamp(min=1)).numpy())
    vectors = np.concatenate(out)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


class Embedder:
    """query: the player's line; doc: a skill's description; same: line against line (examples)."""

    def __init__(self, name, query, doc, same, params):
        self.name, self.query, self.doc, self.same, self.params = name, query, doc, same, params


def embedding_gemma_2():
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("google/embeddinggemma-2", device="cpu",
                                config_kwargs={"vision_config": None, "audio_config": None})
    encode = lambda texts, prompt: model.encode(list(texts), prompt_name=prompt, normalize_embeddings=True,
                                                batch_size=32)
    return Embedder("EmbeddingGemma 2 (text)", lambda t: encode(t, "SearchQuery"), lambda t: encode(t, "Document"),
                    lambda t: encode(t, "STS"), sum(p.numel() for p in model.parameters()))


def multilingual_e5_small():
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu")
    encode = lambda texts, prefix: model.encode([prefix + text for text in texts], normalize_embeddings=True,
                                                batch_size=64)
    return Embedder("multilingual-e5-small", lambda t: encode(t, "query: "), lambda t: encode(t, "passage: "),
                    lambda t: encode(t, "query: "), sum(p.numel() for p in model.parameters()))


def mmbert_pretrained():
    tokenizer = AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small")
    model = AutoModel.from_pretrained("jhu-clsp/mmBERT-small").eval()
    encode = lambda texts: mean_pool(model, tokenizer, list(texts))
    return Embedder("mmBERT-small, untrained", encode, encode, encode, sum(p.numel() for p in model.parameters()))


def skills_encoder(checkpoint):
    """The encoder inside the shipped skills model, mean-pooled (laya's embed_fn_from_agent), rebuilt
    the way export_student.py rebuilds it: evenly kept layers and factorised embeddings."""
    import torch.nn as nn
    from train_pretrained import PretrainedDecisionModel
    from train_small import FactorisedEmbedding
    blob = torch.load(checkpoint, map_location="cpu", weights_only=False)
    model = PretrainedDecisionModel(blob["encoder"])
    if blob.get("layers"):
        existing = model.encoder.layers
        keep = [round(i * (len(existing) - 1) / (blob["layers"] - 1)) for i in range(blob["layers"])]
        model.encoder.layers = nn.ModuleList([existing[i] for i in keep])
        model.encoder.config.num_hidden_layers = blob["layers"]
    if blob.get("factorise"):
        embeddings = model.encoder.embeddings
        embeddings.tok_embeddings = FactorisedEmbedding(embeddings.tok_embeddings, blob["factorise"])
    model.load_state_dict(blob["state_dict"])
    model = model.encoder.eval()
    tokenizer = AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small")
    encode = lambda texts: mean_pool(model, tokenizer, list(texts))
    return Embedder("our skills model's encoder", encode, encode, encode, sum(p.numel() for p in model.parameters()))


class Scorer:
    """Ranks skills for a line by an embedding: against each skill's description, or its seed lines."""

    def __init__(self, embedder, mode):
        self.embedder, self.mode = embedder, mode
        if mode == "description":
            texts = [f"{skill.lower().replace('_', ' ')}: {SKILLS[skill][0]}" for skill in SKILL_ORDER]
            self.docs = embedder.doc(texts)
        else:
            rng = random.Random(0)
            self.examples = {}
            for skill in SKILL_ORDER:
                seeds = [seed if isinstance(seed, str) else seed[0] for seed in SKILLS[skill][1]]
                self.examples[skill] = embedder.same(rng.sample(seeds, min(EXAMPLES_PER_SKILL, len(seeds))))
        self.cache = {}

    def scores(self, text):
        if text not in self.cache:
            if self.mode == "description":
                sims = self.docs @ self.embedder.query([text])[0]
                self.cache[text] = dict(zip(SKILL_ORDER, sims))
            else:
                line = self.embedder.same([text])[0]
                # Mean of the three closest seed lines: one odd seed should not decide.
                self.cache[text] = {skill: float(np.sort(vectors @ line)[-3:].mean())
                                    for skill, vectors in self.examples.items()}
        return self.cache[text]

    def top(self, text, universe, k):
        scores = self.scores(text)
        return sorted(universe, key=lambda skill: -scores[skill])[:k]


class Models:
    def __init__(self, gate, route, skills, tokenizer):
        self.gate, self.route, self.skills, self.tok = gate, route, skills, tokenizer
        self.cache = {}

    def _memo(self, key, compute):
        if key not in self.cache:
            self.cache[key] = compute()
        return self.cache[key]

    def routed(self, text):
        return self._memo(("route", text), lambda: sorted(
            probabilities(self.route, self.tok, text, ROUTES, ROUTE).items(), key=lambda item: -item[1]))

    def gated(self, text):
        return self._memo(("gate", text), lambda: max(
            probabilities(self.gate, self.tok, text, taxonomy.CATEGORIES, STAGE1).items(), key=lambda item: item[1])[0])

    def choose(self, text, skills):
        """The skills model's pick among these skills and "nothing", in the catalogue's order."""
        ordered = [skill for skill in SKILL_ORDER if skill in set(skills)]
        options = dict({skill: SKILLS[skill][0] for skill in ordered}, **NOTHING)
        probs = self._memo(("skills", text, tuple(ordered)),
                           lambda: probabilities(self.skills, self.tok, text, options, STAGE3))
        answer = max(probs.items(), key=lambda item: item[1])[0]
        return answer, float(probs[answer])


def router_groups(ranked):
    chosen = [ranked[0][0]]
    if ranked[0][1] < 0.6 and ranked[1][0] in taxonomy.GROUPS:
        chosen.append(ranked[1][0])
    return [skill for group in chosen for skill in taxonomy.skills_in(group)]


def pipelines(models, scorer):
    """name -> decide(text) -> (answer, the skills model's certainty or None when it was not asked)."""

    def shipped(text):
        category = models.gated(text)
        if category in ("TALKING", taxonomy.BEYOND):
            return ("NONE" if category == "TALKING" else taxonomy.BEYOND), None
        ranked = models.routed(text)
        if ranked[0][0] in ("TALKING", taxonomy.BEYOND):
            return "NONE", None
        return models.choose(text, router_groups([item for item in ranked if item[0] in taxonomy.GROUPS]))

    def after_router(narrow):
        def decide(text):
            ranked = models.routed(text)
            if ranked[0][0] == "TALKING":
                return "NONE", None
            if ranked[0][0] == taxonomy.BEYOND:
                return taxonomy.BEYOND, None
            return models.choose(text, narrow(text, ranked))
        return decide

    table = {"v14 as shipped (gate, router, skills)": shipped,
             "v15 shape: router, then the group's skills": after_router(lambda text, ranked: router_groups(ranked))}
    if scorer is None:
        return table
    for k in (3, 6):
        table[f"router's branch, then search keeps {k}"] = after_router(lambda text, ranked, k=k: scorer.top(
            text, [s for s in SKILL_ORDER if CATEGORY_OF[s] == taxonomy.GROUPS[ranked[0][0]][0]], k))
        table[f"router says it's a request, search keeps {k} of all"] = after_router(
            lambda text, ranked, k=k: scorer.top(text, SKILL_ORDER, k))
    table["router's group plus search's 3"] = after_router(
        lambda text, ranked: sorted(set(router_groups(ranked)) | set(scorer.top(text, SKILL_ORDER, 3))))
    table["no router: search keeps 6, skills model decides"] = lambda text: models.choose(
        text, scorer.top(text, SKILL_ORDER, 6))
    return table


def evaluate(decide, rows):
    tally = collections.defaultdict(lambda: [0, 0])
    sure = {"right": [], "wrong": []}
    answers = {}
    for row in rows:
        expected = row["expected"]
        answer, certainty = decide(row["text"])
        right = answer == expected or (expected in ("NONE", taxonomy.BEYOND) and answer in ("NONE", taxonomy.BEYOND))
        kind = "beyond" if expected == taxonomy.BEYOND else "talk" if expected == "NONE" else "request"
        for bucket in ("all", kind):
            tally[bucket][0] += right
            tally[bucket][1] += 1
        if certainty is not None and kind == "request":
            sure["right" if right else "wrong"].append(certainty)
        answers[row["text"]] = (answer, right)
    return tally, sure, answers


def route_of(expected):
    return "TALKING" if expected == "NONE" else taxonomy.BEYOND if expected == taxonomy.BEYOND else taxonomy.GROUP_OF[expected]


def router_report(models, rows):
    """How sure the router is when it is right and when it is wrong, and every line the v15 shape misses."""
    right, wrong = [], []
    misses = []
    for row in rows:
        ranked = models.routed(row["text"])
        top, certainty = ranked[0]
        expected_route = route_of(row["expected"])
        nothing = {"TALKING", taxonomy.BEYOND}
        ok = top == expected_route or (top in nothing and expected_route in nothing)
        (right if ok else wrong).append(certainty)
    lines = ["## The router's certainty", "",
             f"Right {len(right)} times, mean certainty {np.mean(right):.2f}, {sum(c >= 0.9 for c in right)} of them at 0.9 "
             f"or more. Wrong {len(wrong)} times, mean certainty {np.mean(wrong):.2f}, {sum(c >= 0.9 for c in wrong)} of "
             "them at 0.9 or more.", ""]
    return lines


def misses_report(models, rows, decide):
    lines = ["## Every line the v15 shape gets wrong", "", "| line | expected | router said | then | skills model said |",
             "| --- | --- | --- | --- | --- |"]
    for row in rows:
        expected = row["expected"]
        answer, certainty = decide(row["text"])
        if answer == expected or (expected in ("NONE", taxonomy.BEYOND) and answer in ("NONE", taxonomy.BEYOND)):
            continue
        ranked = models.routed(row["text"])
        said = f"{answer} ({certainty:.2f})" if certainty is not None else "-"
        lines.append(f"| {row['text']} | {expected} | {ranked[0][0]} ({ranked[0][1]:.2f}) | "
                     f"{ranked[1][0]} ({ranked[1][1]:.2f}) | {said} |")
    return lines + [""]


def knn_report(embedder, rows, baseline):
    """The embedding alone, no decision model: the skill (or "nothing") whose seed lines are closest."""
    rng = random.Random(0)
    examples = {}
    for skill in SKILL_ORDER + ["NONE"]:
        seeds = [seed if isinstance(seed, str) else seed[0] for seed in SKILLS[skill][1]]
        examples[skill] = embedder.same(rng.sample(seeds, min(120 if skill == "NONE" else EXAMPLES_PER_SKILL, len(seeds))))
    right = 0
    tally = collections.Counter()
    for row in rows:
        line = embedder.same([row["text"]])[0]
        scores = {skill: float(np.sort(vectors @ line)[-3:].mean()) for skill, vectors in examples.items()}
        answer = max(scores, key=scores.get)
        expected = row["expected"]
        ok = answer == expected or (expected in ("NONE", taxonomy.BEYOND) and answer == "NONE")
        right += ok
        kind = "talk" if expected in ("NONE", taxonomy.BEYOND) else "request"
        tally[kind, ok] += 1
        if baseline is not None:
            tally["v15 wrong, this right" if ok and not baseline[row["text"]][1] else
                  "v15 right, this wrong" if not ok and baseline[row["text"]][1] else "same"] += 1
    return (f"| {embedder.name} | {right}/{len(rows)} | {tally['request', True]}/{tally['request', True] + tally['request', False]} | "
            f"{tally['talk', True]}/{tally['talk', True] + tally['talk', False]} | {tally['v15 wrong, this right']} | "
            f"{tally['v15 right, this wrong']} |")


def recall(scorer, rows):
    requests = [row for row in rows if row["expected"] in taxonomy.GROUP_OF]
    hits = collections.Counter()
    for row in requests:
        expected = row["expected"]
        ranked = scorer.top(row["text"], SKILL_ORDER, len(SKILL_ORDER))
        branch = [s for s in ranked if CATEGORY_OF[s] == CATEGORY_OF[expected]]
        for k in (1, 3, 6, 10):
            hits[f"all {k}"] += expected in ranked[:k]
        for k in (3, 6):
            hits[f"branch {k}"] += expected in branch[:k]
    return {key: value / len(requests) for key, value in hits.items()}, len(requests)


def footprint(load):
    process = psutil.Process()
    before = process.memory_info().rss
    started = time.perf_counter()
    embedder = load()
    loaded = time.perf_counter() - started
    grown = (process.memory_info().rss - before) / 1e6
    lines = ["I'm going to take a bath.", "can you get me a fish then?", "traz umas maçãs pra mim?"] * 10
    embedder.query(lines[:2])  # warm up
    started = time.perf_counter()
    for line in lines:
        embedder.query([line])
    per_line = (time.perf_counter() - started) / len(lines) * 1000
    return embedder, loaded, grown, per_line


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default=str(Path.home() / "laya-spike/data/play-eval.jsonl"))
    parser.add_argument("--models", default=str(Path.home() / "laya-spike"))
    parser.add_argument("--out", default="../benchmarks/shortlist-experiment.md")
    parser.add_argument("--only", nargs="*", help="embedders to run: gemma e5 mmbert ours")
    parser.add_argument("--alone", action="store_true", help="the embedding alone as the classifier, no decision model")
    args = parser.parse_args()
    torch.set_num_threads(THREADS)
    models_dir = Path(args.models)
    load = lambda folder: onnxruntime.InferenceSession(str(models_dir / folder / "model-int8.onnx"),
                                                       providers=["CPUExecutionProvider"])
    models = Models(load("coarse-v7"), load("route-v4"), load("clean-56m-v14"),
                    AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small"))
    rows = [row for row in map(json.loads, open(args.set, encoding="utf-8")) if not row["arguable"]]

    loaders = {"gemma": embedding_gemma_2, "e5": multilingual_e5_small, "mmbert": mmbert_pretrained,
               "ours": lambda: skills_encoder(models_dir / "clean-56m-v14" / "model.pt")}
    chosen = args.only or list(loaders)

    if args.alone:
        _, _, baseline = evaluate(pipelines(models, None)["v15 shape: router, then the group's skills"], rows)
        lines = ["# Experiment: the embedding alone, no decision model", "",
                 "Each line goes to the skill, or to nothing asked, whose seed lines (40 a skill, 120 of talk) are "
                 "closest: the mean of the three closest. Nothing trained.", "",
                 "| embedder | all | requests | talk and beyond | v15 shape wrong, this right | v15 shape right, this wrong |",
                 "| --- | --- | --- | --- | --- | --- |"]
        for key in chosen:
            lines.append(knn_report(loaders[key](), rows, baseline))
            print(lines[-1], flush=True)
        Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("wrote", args.out)
        return

    report = ["# Experiment: an embedding shortlist before the skills model", "",
              f"Play set: `{args.set}`, {len(rows)} lines (arguable ones left out). Models: gate coarse-v7, "
              "router route-v4, skills clean-56m-v14 (v14, as shipped), with v14 wording. Nothing trained. "
              f"Embedders on CPU, {THREADS} threads.", "",
              "Certainty is the skills model's probability for its answer, on request lines it was asked about.", ""]
    baseline = None
    results = []
    sizes = []
    for key in [None] + chosen:
        if key is None:
            scorers = [("", None)]
        else:
            embedder, loaded, grown, per_line = footprint(loaders[key])
            sizes.append((embedder.name, embedder.params, grown, loaded, per_line))
            scorers = [(f"{embedder.name}, {mode}", Scorer(embedder, mode)) for mode in ("description", "examples")]
        for label, scorer in scorers:
            if scorer is not None:
                rates, count = recall(scorer, rows)
                results.append(("recall", label, rates, count))
            for name, decide in pipelines(models, scorer).items():
                if scorer is not None and not name.startswith(("router's", "router says", "no router")):
                    continue
                tally, sure, answers = evaluate(decide, rows)
                if baseline is None and name.startswith("v15 shape"):
                    baseline = answers
                results.append(("pipeline", label, name, tally, sure, answers))
            print("done", label or "baselines", flush=True)

    report += router_report(models, rows)
    report += misses_report(models, rows, pipelines(models, None)["v15 shape: router, then the group's skills"])
    # Parameters, not the process's growth: memory-mapped weights and temporary copies make that unreliable.
    report += ["## Embedders", "", "| embedder | parameters | load (s) | per line (ms) |", "| --- | --- | --- | --- |"]
    report += [f"| {name} | {params / 1e6:.0f}M | {loaded:.1f} | {per_line:.1f} |"
               for name, params, grown, loaded, per_line in sizes]
    report += ["", "## Is the right skill among the search's top k? (request lines only)", "",
               "| embedder, scored against | top 1 | top 3 | top 6 | top 10 | within the right branch: top 3 | top 6 |",
               "| --- | --- | --- | --- | --- | --- | --- |"]
    for entry in results:
        if entry[0] == "recall":
            _, label, rates, count = entry
            report.append(f"| {label} | " + " | ".join(f"{rates[key]:.2f}" for key in
                                                       ("all 1", "all 3", "all 6", "all 10", "branch 3", "branch 6")) + " |")
    report += ["", "## Pipelines", "",
               "| embedder, scored against | pipeline | all | requests | talk | beyond | certainty when right | when wrong | sure (≥0.9) |",
               "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    best = None
    for entry in results:
        if entry[0] != "pipeline":
            continue
        _, label, name, tally, sure, answers = entry
        cell = lambda bucket: f"{tally[bucket][0]}/{tally[bucket][1]}" if tally[bucket][1] else "-"
        certain = sure["right"] + sure["wrong"]
        report.append(f"| {label or '-'} | {name} | {cell('all')} | {cell('request')} | {cell('talk')} | {cell('beyond')} | "
                      f"{np.mean(sure['right']) if sure['right'] else 0:.2f} | {np.mean(sure['wrong']) if sure['wrong'] else 0:.2f} | "
                      f"{sum(c >= 0.9 for c in certain)}/{len(certain)} |")
        if label and (best is None or tally["all"][0] > best[3]["all"][0]):
            best = (label, name, answers, tally)
    if best and baseline:
        label, name, answers, _ = best
        fixed = [text for text, (answer, right) in answers.items() if right and not baseline[text][1]]
        broken = [text for text, (answer, right) in answers.items() if not right and baseline[text][1]]
        report += ["", f"## Best variant against the v15 shape: {label}, {name}", "",
                   "Fixed:", ""] + [f"- {text} -> {answers[text][0]}" for text in fixed] + \
                  ["", "Broken:", ""] + [f"- {text} -> {answers[text][0]} (was {baseline[text][0]})" for text in broken]
    out = Path(args.out)
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    print("wrote", out)


if __name__ == "__main__":
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    main()
