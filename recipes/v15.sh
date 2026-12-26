# v15 (2026-12-26): English-only native ModernBERT (Ettin 17m gate, 32m router, 68m skills).
# - fails fast on validate_data.py, unit tests, and Ettin token budgets before spending GPU time
# - English-only (--locales en --no-translate): skips NLLB translation and non-English MASSIVE
# - native unpruned Ettin (7L / 10L / 19L, 50k EN vocab, zero pruning, zero SVD compression)
# - gate and router keep GeGLU Wo + scorer in fp32 (--keep-fp32 Wo,scorer) to avoid dynamic int8 outliers
# - 70% of skill examples shaped as the mod shows them, with mined hard negatives for talk and requests
set -e
cd ~/Projects/plastic-memories/models/train
PY=../.venv/bin/python
echo "== validate $(date)"
HF_HUB_OFFLINE=1 $PY validate_data.py
for t in test_*.py; do HF_HUB_OFFLINE=1 $PY "$t"; done
HF_HUB_OFFLINE=1 $PY test_budget.py --encoder jhu-clsp/ettin-encoder-17m --gate-head 192 --route-head 304
echo "== base pool (English-only, for gate and router) $(date)"
$PY build_data.py --locales en --no-translate --massive-per-locale 8000 --out ../data/pool-v15-base.jsonl
echo "== gate v15 (Ettin-17m, 7L native) $(date)"
$PY build_gate_data.py --pool ../data/pool-v15-base.jsonl --out ../data/v15-coarse-pool.jsonl
$PY split.py ../data/v15-coarse-pool.jsonl ../data/v15-coarse-train.jsonl ../data/v15-coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/ettin-encoder-17m --layers 0 --factorise 0 --epochs 3 --pool ../data/v15-coarse-train.jsonl --eval ../data/v15-coarse-eval.jsonl --length 256 --head-length 192 --out ../checkpoints/v15-ettin17-gate
$PY export_student.py --checkpoint ../checkpoints/v15-ettin17-gate/model.pt --out ../checkpoints/v15-ettin17-gate --length 256 --head-length 192 --slots 5 --keep-fp32 Wo,scorer --force-quant --eval ../data/v15-coarse-eval.jsonl
echo "== router v15 (Ettin-32m, 10L native) $(date)"
$PY build_route_data.py --pool ../data/pool-v15-base.jsonl --out ../data/v15-route-pool.jsonl
$PY split.py ../data/v15-route-pool.jsonl ../data/v15-route-train.jsonl ../data/v15-route-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/ettin-encoder-32m --layers 0 --factorise 0 --epochs 3 --pool ../data/v15-route-train.jsonl --eval ../data/v15-route-eval.jsonl --length 384 --head-length 304 --out ../checkpoints/v15-ettin32-route
$PY export_student.py --checkpoint ../checkpoints/v15-ettin32-route/model.pt --out ../checkpoints/v15-ettin32-route --length 384 --head-length 304 --slots 16 --keep-fp32 Wo,scorer --force-quant --eval ../data/v15-route-eval.jsonl
echo "== mine hard negatives with router v15 $(date)"
$PY mine_negatives.py --route ../checkpoints/v15-ettin32-route/model-int8.onnx --out ../data/tempts-v15-ettin.json
echo "== skills pool (with v15 hard negatives) $(date)"
$PY build_data.py --locales en --no-translate --massive-per-locale 8000 --tempts ../data/tempts-v15-ettin.json --out ../data/pool-v15-ettin.jsonl
$PY split.py ../data/pool-v15-ettin.jsonl ../data/v15-ettin-train.jsonl ../data/v15-ettin-eval.jsonl 10
echo "== skills v15 (Ettin-68m, 19L native) $(date)"
$PY train_small.py --encoder jhu-clsp/ettin-encoder-68m --layers 0 --factorise 0 --epochs 3 --pool ../data/v15-ettin-train.jsonl --eval ../data/v15-ettin-eval.jsonl --length 320 --head-length 220 --out ../checkpoints/v15-ettin68-skills
$PY export_student.py --checkpoint ../checkpoints/v15-ettin68-skills/model.pt --out ../checkpoints/v15-ettin68-skills --length 320 --head-length 220 --slots 16 --eval ../data/v15-ettin-eval.jsonl
echo "== benchmark $(date)"
$PY benchmark.py --name v15 --gate ../checkpoints/v15-ettin17-gate --route ../checkpoints/v15-ettin32-route --skills ../checkpoints/v15-ettin68-skills --eval ../data/v15-ettin-eval.jsonl
echo "== done $(date)"
