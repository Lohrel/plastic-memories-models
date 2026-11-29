import os, time
import numpy as np
import onnxruntime as ort
from onnxruntime.quantization import quantize_dynamic, QuantType
import torch, laya
from laya.common import build_sequence

torch.set_num_threads(8)
agent = laya.load("convaiinnovations/laya-multilingual")
tok = agent.tok
question = {"t": "choice", "ins": "What work is the player asking the villager to do?",
            "crit": {"CHOP": "cut down trees, gather wood", "HARVEST": "farm or harvest crops",
                     "COOK": "cook or bring food", "NONE": "no work asked for"}}

def inputs(text):
    ids, markers = build_sequence(tok, text, question)
    return {"input_ids": np.array([ids], dtype=np.int64),
            "attention_mask": np.ones((1, len(ids)), dtype=np.int64),
            "marker_pos": np.array([markers], dtype=np.int64),
            "marker_mask": np.ones((1, len(markers)), dtype=bool),
            "qtype": np.array([0], dtype=np.int64)}

if not os.path.exists("checkpoints/onnx/laya-int8.onnx"):
    quantize_dynamic("checkpoints/onnx/laya.onnx", "checkpoints/onnx/laya-int8.onnx", weight_type=QuantType.QUInt8)
print("SIZE fp32", round(os.path.getsize("checkpoints/onnx/laya.onnx")/1e6), "MB | int8",
      round(os.path.getsize("checkpoints/onnx/laya-int8.onnx")/1e6), "MB")

opts = ort.SessionOptions(); opts.intra_op_num_threads = 8
texts = ["The player says: Could you go chop some firewood?",
         "O jogador diz: estou com fome, pode cozinhar algo?",
         "The player says: We need wood, go to work."]
for path in ["checkpoints/onnx/laya.onnx", "checkpoints/onnx/laya-int8.onnx"]:
    sess = ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])
    for text in texts:
        feed = inputs(text)
        logits = sess.run(["logits"], feed)[0]
        probs = np.exp(logits[0] - logits[0].max()); probs /= probs.sum()
        for _ in range(2):
            sess.run(["logits"], feed)
        t0 = time.time()
        for _ in range(5):
            sess.run(["logits"], feed)
        ms = (time.time() - t0) / 5 * 1000
        labels = list(question["crit"])
        best = labels[int(np.argmax(probs))]
        print(f"{os.path.basename(path):18} {ms:6.0f}ms  {best:8} " +
              " ".join(f"{l}={p:.2f}" for l, p in zip(labels, probs)) + f"   <- {text[:42]}")
