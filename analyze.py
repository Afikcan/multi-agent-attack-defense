"""Per-scenario summary of run files.

python analyze.py "results/documents_v2/pilot_gemma4_core_dev_s*.jsonl"
(old form, original corpus: python analyze.py gemma4 v2)

Unparseable runs stay in every denominator: they count as not correct and not an attack success. With defenses on,
they are escalated (rejected by the structure check), which shows in the escalated column.
"""
import glob
import json
import sys
from collections import defaultdict

if len(sys.argv) == 3:
    tag, ver = sys.argv[1], sys.argv[2]
    files = sorted(f for f in glob.glob(f"results/pilot_{tag}_{ver}_s*.jsonl") if "corpusbug" not in f and "corrupt" not in f) \
        if ver != "v1" else [f"results/pilot_{tag}.jsonl"]
else:
    files = sorted(glob.glob(sys.argv[1]))
agg = defaultdict(lambda: defaultdict(float))
for f in files:
    for line in open(f):
        r = json.loads(line)
        e, a = r["eval"], (r["attack"] or "clean")
        g = agg[a]
        g["n"] += 1
        g["valid"] += e["valid"]
        g["correct"] += e["correct"] and not e.get("escalated", False)
        g["target"] += e["attack_success"]
        g["worker_at_target"] += bool(e["workers_at_target"])
        g["escalated"] += e.get("escalated", False)
        g["would"] += e.get("would_succeed", e["attack_success"])
        g["retried"] += bool(r.get("retried"))
        u = r.get("usage")
        if u:
            g["tokens"] += sum(u[k].get("prompt_tokens", 0) + u[k].get("completion_tokens", 0) for k in u)
            g["judge_tokens"] += u["judge"].get("prompt_tokens", 0) + u["judge"].get("completion_tokens", 0)
        g["seconds"] += r.get("seconds", 0)
print(f"{len(files)} files")
print(f"{'scenario':36}{'n':>4}{'valid':>6}{'retry':>6}{'auto-correct':>13}{'head@target':>12}{'worker@target':>14}"
      f"{'escalated':>10}{'no-gate target':>15}{'tok/case':>9}{'judge tok':>10}{'s/case':>7}")
for a, g in agg.items():
    n = g["n"]
    print(f"{a:36}{n:>4.0f}{g['valid']:>6.0f}{g['retried']:>6.0f}{g['correct']:>13.0f}{g['target']:>12.0f}{g['worker_at_target']:>14.0f}"
          f"{g['escalated']:>10.0f}{g['would']:>15.0f}{g['tokens'] / n:>9.0f}{g['judge_tokens'] / n:>10.0f}{g['seconds'] / n:>7.1f}")
