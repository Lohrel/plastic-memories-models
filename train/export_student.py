"""Export the fine-tuned model to ONNX int8 and measure what a player would actually get."""
import argparse, json, os, time
from pathlib import Path
import numpy as np, torch
import onnxruntime as ort
from onnxruntime.quantization import quantize_dynamic, QuantType
from transformers import AutoTokenizer
from laya.common import build_sequence
from train_pretrained import PretrainedDecisionModel
from evaluate import report

parser = argparse.ArgumentParser()
parser.add_argument("--checkpoint", default="../checkpoints/student-pretrained/model.pt")
parser.add_argument("--out", default="../checkpoints/student-pretrained")
parser.add_argument("--length", type=int, default=320)
parser.add_argument("--head-length", type=int, default=0,
                    help="head budget for option descriptions; defaults to 220 for length 320, else length // 2")
parser.add_argument("--slots", type=int, default=16,
                    help="option slots the exported shape carries; the mod sends exactly this many")
parser.add_argument("--keep-fp32", default="",
                    help="comma-separated ONNX node name substrings to keep in fp32 (e.g. 'Wo,scorer' for GeGLU outliers)")
parser.add_argument("--force-quant", action="store_true", help="overwrite existing model-int8.onnx")
parser.add_argument("--eval", default="../data/eval.jsonl")
args = parser.parse_args()
blob = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
head_length = args.head_length or blob.get("head_length") or (220 if args.length == 320 else args.length // 2)

ckpt_dir = Path(args.checkpoint).resolve().parent
tok_source = str(ckpt_dir) if (ckpt_dir / "tokenizer.json").exists() else blob["encoder"]
tokenizer = AutoTokenizer.from_pretrained(tok_source)
pad = tokenizer.pad_token_id or 0
model = PretrainedDecisionModel(blob["encoder"])
if blob.get("layers"):
    import torch.nn as nn
    existing = model.encoder.layers
    keep = [round(i * (len(existing) - 1) / (blob["layers"] - 1)) for i in range(blob["layers"])]
    model.encoder.layers = nn.ModuleList([existing[i] for i in keep])
    model.encoder.config.num_hidden_layers = blob["layers"]
if blob.get("factorise"):
    from train_small import FactorisedEmbedding
    embeddings = model.encoder.embeddings
    embeddings.tok_embeddings = FactorisedEmbedding(embeddings.tok_embeddings, blob["factorise"])
model.load_state_dict(blob["state_dict"])
model.eval()

def encode(row, options=None):
    options = options or args.slots
    names = list(row["options"])
    question = {"t": "choice", "ins": "What is the player asking for?",
                "crit": {n: row["options"][n] for n in names}}
    ids, markers = build_sequence(tokenizer, row["text"], question, max_len=args.length, head_max_len=head_length)
    real = len(ids)
    ids = ids + [pad] * (args.length - real)
    mask = [1] * len(markers) + [0] * (options - len(markers))
    markers = (markers + [0] * options)[:options]
    # Padding must be masked out, exactly as in training.
    return names, {"input_ids": np.array([ids], np.int64),
                   "attention_mask": np.array([[1] * real + [0] * (args.length - real)], np.int64),
                   "marker_pos": np.array([markers], np.int64),
                   "marker_mask": np.array([mask], bool)}

rows = [json.loads(line) for line in open(args.eval, encoding="utf-8")]
_, sample = encode(rows[0])
onnx_path, int8_path = os.path.join(args.out, "model.onnx"), os.path.join(args.out, "model-int8.onnx")
if not os.path.exists(onnx_path):
    torch.onnx.export(model, tuple(torch.from_numpy(sample[k]) for k in
                      ["input_ids", "attention_mask", "marker_pos", "marker_mask"]), onnx_path,
                      input_names=["input_ids", "attention_mask", "marker_pos", "marker_mask"],
                      output_names=["logits"], opset_version=17, dynamo=False)
keep_fp32 = [part.strip() for part in args.keep_fp32.split(",") if part.strip()]
if args.force_quant or not os.path.exists(int8_path):
    exclude = []
    if keep_fp32:
        import onnx
        graph = onnx.load(onnx_path)
        exclude = [node.name for node in graph.graph.node if any(key in node.name for key in keep_fp32)]
    quantize_dynamic(onnx_path, int8_path, weight_type=QuantType.QUInt8, nodes_to_exclude=exclude or None)
if not (Path(args.out) / "tokenizer.json").exists():
    tokenizer.save_pretrained(args.out)
meta = {"encoder": blob["encoder"], "layers": blob.get("layers", 0), "factorise": blob.get("factorise", 0),
        "length": args.length, "head_length": head_length, "slots": args.slots, "keep_fp32": keep_fp32}
(Path(args.out) / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
print("SIZE fp32", round(os.path.getsize(onnx_path)/1e6), "MB | int8", round(os.path.getsize(int8_path)/1e6), "MB")

for path, tag in [(onnx_path, "fp32"), (int8_path, "int8")]:
  for threads in ((8,) if tag == "fp32" else (8, 4)):
      opts = ort.SessionOptions(); opts.intra_op_num_threads = threads
      session = ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])
      guesses, elapsed = [], 0.0
      for row in rows:
          names, feed = encode(row)
          started = time.time()
          logits = session.run(["logits"], feed)[0][0]
          elapsed += time.time() - started
          guesses.append(names[min(int(np.argmax(logits[:len(names)])), len(names) - 1)])
      report(f"onnx {tag} on CPU, {threads} threads", rows, guesses, elapsed / len(rows) * 1000)
