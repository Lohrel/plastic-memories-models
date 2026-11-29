import os, time
import numpy as np
import torch, laya
from laya.common import build_sequence
from onnxruntime.quantization import quantize_dynamic, QuantType
import onnxruntime as ort

LEN = 256  # every input is padded to this; attention_mask hides the padding
torch.set_num_threads(8)
agent = laya.load("convaiinnovations/laya-multilingual")
model, tok = agent.model.eval(), agent.tok
question = {"t": "choice", "ins": "What work is the player asking the villager to do?",
            "crit": {"CHOP": "cut down trees, gather wood", "HARVEST": "farm or harvest crops",
                     "COOK": "cook or bring food", "NONE": "no work asked for"}}

def feed(text, options=4):
    ids, markers = build_sequence(tok, text, question)
    pad = tok.pad_token_id or 0
    mask = [1] * len(ids) + [0] * (LEN - len(ids))
    ids = ids + [pad] * (LEN - len(ids))
    markers = markers + [0] * (options - len(markers))
    return {"input_ids": np.array([ids], np.int64), "attention_mask": np.array([mask], np.int64),
            "marker_pos": np.array([markers], np.int64),
            "marker_mask": np.ones((1, options), bool), "qtype": np.array([0], np.int64)}

sample = feed("The player says: Could you go chop some firewood?")
args = tuple(torch.from_numpy(sample[k]) for k in
             ["input_ids", "attention_mask", "marker_pos", "marker_mask", "qtype"])
if not os.path.exists("checkpoints/onnx/fixed.onnx"):
    torch.onnx.export(model, args, "checkpoints/onnx/fixed.onnx",
        input_names=["input_ids", "attention_mask", "marker_pos", "marker_mask", "qtype"],
        output_names=["logits", "act_logits"], opset_version=17, dynamo=False)
if not os.path.exists("checkpoints/onnx/fixed-int8.onnx"):
    quantize_dynamic("checkpoints/onnx/fixed.onnx", "checkpoints/onnx/fixed-int8.onnx", weight_type=QuantType.QUInt8)
print("SIZES fp32", round(os.path.getsize("checkpoints/onnx/fixed.onnx")/1e6), "MB  int8",
      round(os.path.getsize("checkpoints/onnx/fixed-int8.onnx")/1e6), "MB")

texts = ["The player says: Could you go chop some firewood?",
         "O jogador diz: estou com fome, pode cozinhar algo?",
         "The player says: We need wood, go to work."]
labels = list(question["crit"])

def show(tag, probs, ms):
    print(f"{tag:12} {ms:5.0f}ms  " + "  ".join(f"{l}={p:.2f}" for l, p in zip(labels, probs)))

for text in texts:
    print("-", text[:50])
    f = feed(text)
    with torch.no_grad():
        t0 = time.time()
        logits = model(*(torch.from_numpy(f[k]) for k in
            ["input_ids","attention_mask","marker_pos","marker_mask","qtype"]))[0][0].numpy()
        tms = (time.time()-t0)*1000
    show("torch fp32", np.exp(logits-logits.max())/np.exp(logits-logits.max()).sum(), tms)
    for path, tag in [("checkpoints/onnx/fixed.onnx", "onnx fp32"), ("checkpoints/onnx/fixed-int8.onnx", "onnx int8")]:
        opts = ort.SessionOptions(); opts.intra_op_num_threads = 8
        sess = ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])
        out = sess.run(["logits"], f)[0][0]
        for _ in range(2): sess.run(["logits"], f)
        t0 = time.time()
        for _ in range(5): sess.run(["logits"], f)
        show(tag, np.exp(out-out.max())/np.exp(out-out.max()).sum(), (time.time()-t0)/5*1000)
