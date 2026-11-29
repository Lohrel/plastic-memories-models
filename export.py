import json, os, time
import numpy as np
import torch
import laya
from laya.common import build_sequence

torch.set_num_threads(8)
agent = laya.load("convaiinnovations/laya-multilingual")
model, tok = agent.model.eval(), agent.tok

# Laya's internal question shape: t=type, ins=instructions, crit=criteria.
question = {"t": "choice", "ins": "What work is the player asking the villager to do?",
            "crit": {"CHOP": "cut down trees, gather wood", "HARVEST": "farm or harvest crops",
                     "COOK": "cook or bring food", "NONE": "no work asked for"}}
ids, markers = build_sequence(tok, "The player says: Could you go chop some firewood?", question)

input_ids = torch.tensor([ids])
attention_mask = torch.ones_like(input_ids)
marker_pos = torch.tensor([markers])
marker_mask = torch.ones_like(marker_pos, dtype=torch.bool)
qtype = torch.tensor([0])
args = (input_ids, attention_mask, marker_pos, marker_mask, qtype)

with torch.no_grad():
    torch_logits = model(*args)[0]
print("TORCH_LOGITS", [round(float(v), 4) for v in torch_logits[0]])

os.makedirs("onnx", exist_ok=True)
torch.onnx.export(
    model, args, "checkpoints/onnx/laya.onnx",
    input_names=["input_ids", "attention_mask", "marker_pos", "marker_mask", "qtype"],
    output_names=["logits", "act_logits"],
    dynamic_axes={"input_ids": {0: "b", 1: "s"}, "attention_mask": {0: "b", 1: "s"},
                  "marker_pos": {0: "b", 1: "o"}, "marker_mask": {0: "b", 1: "o"},
                  "qtype": {0: "b"}, "logits": {0: "b", 1: "o"}},
    opset_version=17, dynamo=False)
print("EXPORT_OK", round(os.path.getsize("checkpoints/onnx/laya.onnx") / 1e6), "MB")
