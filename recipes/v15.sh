# v15 (planned, not trained yet; 2026-09-25, branch wording-v15): who-acts wording and the training-data study.
# - our own talk weighted like our requests in the gate and router pools (was 1 to 5)
# - hard negatives mined by the shipped router (v4): talk lines shown beside the group they tempt
# - 70% of skill examples shaped as the mod shows them (was 50%)
# - contrast pairs for every measured confusion (dialogues_contrast.py)
# - the user's asterisk scenes on generated requests and talk alike
# - AFFECTION: "a gift from her"
set -e
cd ~/Projects/plastic-memories/models/train
PY=../.venv/bin/python
echo "== mine $(date)"
$PY mine_negatives.py --route ../checkpoints/route-v4/model-int8.onnx --out ../data/tempts-v15.json
echo "== pool $(date)"
$PY build_data.py --massive-per-locale 8000 --tempts ../data/tempts-v15.json --out ../data/pool-v15.jsonl
$PY split.py ../data/pool-v15.jsonl ../data/train.jsonl ../data/eval.jsonl 10
echo "== gate v9 $(date)"
$PY build_gate_data.py --pool ../data/pool-v15.jsonl --out ../data/coarse-pool.jsonl
$PY split.py ../data/coarse-pool.jsonl ../data/coarse-train.jsonl ../data/coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/coarse-train.jsonl --eval ../data/coarse-eval.jsonl --length 256 --head-length 176 --out ../checkpoints/coarse-v9
$PY export_student.py --checkpoint ../checkpoints/coarse-v9/model.pt --out ../checkpoints/coarse-v9 --length 256 --slots 5 --eval ../data/coarse-eval.jsonl
echo "== router v5 $(date)"
$PY build_route_data.py --pool ../data/pool-v15.jsonl --out ../data/route-pool.jsonl
$PY split.py ../data/route-pool.jsonl ../data/route-train.jsonl ../data/route-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/route-train.jsonl --eval ../data/route-eval.jsonl --length 352 --head-length 272 --out ../checkpoints/route-v5
$PY export_student.py --checkpoint ../checkpoints/route-v5/model.pt --out ../checkpoints/route-v5 --length 352 --slots 16 --eval ../data/route-eval.jsonl
echo "== skills v15 $(date)"
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --out ../checkpoints/clean-56m-v15
$PY export_student.py --checkpoint ../checkpoints/clean-56m-v15/model.pt --out ../checkpoints/clean-56m-v15 --length 320 --slots 16
echo "== benchmark $(date)"
cp ../data/eval.jsonl ../data/eval-v15.jsonl
$PY benchmark.py --name v15 --gate ../checkpoints/coarse-v9 --route ../checkpoints/route-v5 --skills ../checkpoints/clean-56m-v15 --eval ../data/eval-v15.jsonl
echo "== done $(date)"
