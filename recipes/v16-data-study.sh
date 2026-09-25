# v16 (2026-09-25, branch wording-v15): the training-data study on top of v15's wording.
# - our own talk weighted like our requests in the gate and router pools (was 1 to 5)
# - hard negatives mined by v15's router: talk lines shown beside the group they tempt
# - 70% of skill examples shaped as the mod shows them (was 50%)
# - contrast pairs for every measured confusion (dialogues_contrast.py)
# - the user's asterisk scenes on generated requests and talk alike
# - AFFECTION: "a gift from her"
set -e
cd ~/laya-spike/train
PY=../.venv/bin/python
echo "== mine $(date)"
$PY mine_negatives.py --route ../route-v5/model-int8.onnx --out ../data/tempts-v16.json
echo "== pool $(date)"
$PY build_data.py --massive-per-locale 8000 --tempts ../data/tempts-v16.json --out ../data/pool-v16.jsonl
$PY split.py ../data/pool-v16.jsonl ../data/train.jsonl ../data/eval.jsonl 10
echo "== gate v10 $(date)"
$PY build_gate_data.py --pool ../data/pool-v16.jsonl --out ../data/coarse-pool.jsonl
$PY split.py ../data/coarse-pool.jsonl ../data/coarse-train.jsonl ../data/coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/coarse-train.jsonl --eval ../data/coarse-eval.jsonl --length 256 --head-length 176 --out ../coarse-v10
$PY export_student.py --checkpoint ../coarse-v10/model.pt --out ../coarse-v10 --length 256 --slots 5 --eval ../data/coarse-eval.jsonl
echo "== router v6 $(date)"
$PY build_route_data.py --pool ../data/pool-v16.jsonl --out ../data/route-pool.jsonl
$PY split.py ../data/route-pool.jsonl ../data/route-train.jsonl ../data/route-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/route-train.jsonl --eval ../data/route-eval.jsonl --length 352 --head-length 272 --out ../route-v6
$PY export_student.py --checkpoint ../route-v6/model.pt --out ../route-v6 --length 352 --slots 16 --eval ../data/route-eval.jsonl
echo "== skills v16 $(date)"
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --out ../clean-56m-v16
$PY export_student.py --checkpoint ../clean-56m-v16/model.pt --out ../clean-56m-v16 --length 320 --slots 16
echo "== benchmark $(date)"
cp ../data/eval.jsonl ../data/eval-v16.jsonl
$PY benchmark.py --name v16 --gate ../coarse-v10 --route ../route-v6 --skills ../clean-56m-v16 --eval ../data/eval-v16.jsonl
echo "== done $(date)"
