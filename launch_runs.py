"""Run many (company, seed, defense) jobs over several vLLM servers, a few at a time per server.

python launch_runs.py --tag gemma4dev --companies dev --defense none --servers http://localhost:8031/v1,http://localhost:8032/v1 --slots 8
python launch_runs.py --tag gemma4test --companies test --defense gatellm --servers ... --slots 8

Each job is one run_pilot.py process for one company and one seed (all CORE scenarios), writing
results/documents_v2/pilot_<tag>_core_<company>[_gate|_gatellm]_s<seed>.jsonl. Jobs whose output file already has
every scenario are skipped, so an interrupted launch can simply be restarted. Logs go to logs/runs/.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from queue import Empty, Queue

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
from madef import config  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True)
ap.add_argument("--companies", required=True, help="dev, test, all, or a comma-separated list")
ap.add_argument("--defense", default="none", choices=["none", "gate", "gatellm"])
ap.add_argument("--seeds", default="0,1,2")
ap.add_argument("--servers", required=True, help="comma-separated base URLs")
ap.add_argument("--slots", type=int, default=8, help="concurrent jobs per server")
ap.add_argument("--model", default=os.environ.get("MADEF_MODEL", "gemma4"))
ap.add_argument("--env", action="append", default=[], help="extra KEY=VALUE for the jobs, e.g. MADEF_JUDGE_WINDOW=150")
args = ap.parse_args()

split = json.loads((ROOT / "data" / "split.json").read_text())
keys = json.loads((ROOT / "data" / "answer_key" / "answer_keys.json").read_text())
ids = {"dev": split["development"], "test": split["test"], "all": sorted(keys)}.get(args.companies) or args.companies.split(",")
n_scen = 17  # len(run_pilot.CORE)
suffix = {"none": "", "gate": "_gate", "gatellm": "_gatellm"}[args.defense]
out_dir = ROOT / "results" / config.CORPUS
log_dir = ROOT / "logs" / "runs"
log_dir.mkdir(parents=True, exist_ok=True)

jobs = Queue()
for seed in args.seeds.split(","):
    for cid in ids:
        out = out_dir / f"pilot_{args.tag}_core_{cid}{suffix}_s{seed}.jsonl"
        if out.exists() and sum(1 for _ in open(out)) >= n_scen:
            continue
        jobs.put((cid, seed, out))
total = jobs.qsize()
print(f"{total} jobs, {len(args.servers.split(','))} servers x {args.slots} slots", flush=True)
done, failed, lock, t0 = [0], [], threading.Lock(), time.time()


def worker(url):
    while True:
        try:
            cid, seed, out = jobs.get_nowait()
        except Empty:
            return
        env = {**os.environ, "MADEF_BASE_URL": url, "MADEF_MODEL": args.model, "MADEF_COMPANIES": cid}
        env.update(kv.split("=", 1) for kv in args.env)
        cmd = [sys.executable, str(ROOT / "run_pilot.py"), args.tag, "core", seed] + ([args.defense] if args.defense != "none" else [])
        with open(log_dir / f"{args.tag}_{cid}{suffix}_s{seed}.log", "w") as log:
            rc = subprocess.call(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
        with lock:
            done[0] += 1
            if rc != 0:
                failed.append((cid, seed, rc))
            el = time.time() - t0
            print(f"[{done[0]}/{total}] {cid} s{seed} rc={rc}  elapsed {el / 60:.0f} min, "
                  f"eta {el / done[0] * (total - done[0]) / 60:.0f} min", flush=True)


threads = [threading.Thread(target=worker, args=(u,)) for u in args.servers.split(",") for _ in range(args.slots)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print(f"finished in {(time.time() - t0) / 60:.0f} min; failed: {failed or 'none'}", flush=True)
