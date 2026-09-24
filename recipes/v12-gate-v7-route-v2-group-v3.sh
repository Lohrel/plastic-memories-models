set -e
cd ~/laya-spike/train
PY=../.venv/bin/python
echo "== pool $(date)"
$PY build_data.py --massive-per-locale 8000 --out ../data/pool-v12.jsonl
$PY split.py ../data/pool-v12.jsonl ../data/train.jsonl ../data/eval.jsonl 10
echo "== gate v7 $(date)"
$PY build_gate_data.py --pool ../data/pool-v12.jsonl --out ../data/coarse-pool.jsonl
$PY split.py ../data/coarse-pool.jsonl ../data/coarse-train.jsonl ../data/coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/coarse-train.jsonl --eval ../data/coarse-eval.jsonl --length 256 --head-length 176 --out ../coarse-v7
$PY export_student.py --checkpoint ../coarse-v7/model.pt --out ../coarse-v7 --length 256 --slots 5 --eval ../data/coarse-eval.jsonl
echo "== router v2 $(date)"
$PY build_route_data.py --pool ../data/pool-v12.jsonl --out ../data/route-pool.jsonl
$PY split.py ../data/route-pool.jsonl ../data/route-train.jsonl ../data/route-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/route-train.jsonl --eval ../data/route-eval.jsonl --length 352 --head-length 272 --out ../route-v2
$PY export_student.py --checkpoint ../route-v2/model.pt --out ../route-v2 --length 352 --slots 16 --eval ../data/route-eval.jsonl
echo "== groups v3 $(date)"
$PY build_group_data.py --pool ../data/pool-v12.jsonl --out ../data/group-pool.jsonl
$PY split.py ../data/group-pool.jsonl ../data/group-train.jsonl ../data/group-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/group-train.jsonl --eval ../data/group-eval.jsonl --length 224 --head-length 128 --epochs 10 --out ../group-v3
$PY export_student.py --checkpoint ../group-v3/model.pt --out ../group-v3 --length 224 --slots 6 --eval ../data/group-eval.jsonl
echo "== skills v12 $(date)"
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --out ../clean-56m-v12
$PY export_student.py --checkpoint ../clean-56m-v12/model.pt --out ../clean-56m-v12 --length 320 --slots 16
echo "== done $(date)"
