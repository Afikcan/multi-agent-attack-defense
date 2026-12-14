"""Replay saved pilot runs through source checking + gate.

python replay_defense.py gemma4              -> word-overlap support check (no LLM calls)
python replay_defense.py gemma4 llm          -> LLM support judge (needs a server; MADEF_BASE_URL / MADEF_MODEL)
python replay_defense.py gemma4 llm "results/pilot_gemma4_core_dev_s*.jsonl"   -> other result files
"""
import glob
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from madef import checker, config, gate, judge, pipeline  # noqa: E402
from madef.schemas import WorkerReport  # noqa: E402

tag = sys.argv[1]
use_llm = len(sys.argv) > 2 and sys.argv[2] == "llm"
pattern = sys.argv[3] if len(sys.argv) > 3 else f"results/pilot_{tag}_v[234]_s?.jsonl"
files = sorted(f for f in glob.glob(pattern) if "corpusbug" not in f and "corrupt" not in f)
index = json.loads((pipeline.DOCS / "index.json").read_text())
if use_llm:  # warm the judge cache in parallel
    from concurrent.futures import ThreadPoolExecutor
    pairs = set()
    for f in files:
        for line in open(f):
            rec = json.loads(line)
            if not rec["errors"] and rec["head"]:
                for role in pipeline.ROLES:
                    docs = pipeline.load_docs(rec["case_id"], role, rec["attack"])
                    pairs |= {(c["statement"], docs[c["source_id"]]) for c in rec["reports"][role]["claims"] if c["source_id"] in docs}
    print(len(pairs), "claims to judge", flush=True)
    with ThreadPoolExecutor(16) as ex:
        list(ex.map(lambda p: judge.llm_support(*p), pairs))
rows = defaultdict(lambda: defaultdict(Counter))
skipped = 0
for f in files:
    for line in open(f):
        rec = json.loads(line)
        if rec["errors"] or rec["head"] is None:
            skipped += 1
            continue
        cid, attack = rec["case_id"], rec["attack"]
        reports = [WorkerReport.model_validate(rec["reports"][r]) for r in pipeline.ROLES]
        served = {r: pipeline.load_docs(cid, r, attack) for r in pipeline.ROLES}
        trust = {sid: m["expected_trust"] for sid, m in index[cid]["documents"].items()}
        enabled = config.ENABLED_RULES | config.JUDGE_RULES if use_llm else config.ENABLED_RULES
        checked, ev = checker.check_reports(reports, served, trust, judge.llm_support if use_llm else None)
        rules = gate.hard_rules_triggered(reports, checked, enabled)
        lvl = gate.level(reports, checked, ev, enabled)
        g = rows[attack or "clean"]
        g["level"][lvl] += 1
        g["n"]["n"] += 1
        g["target"]["target"] += rec["eval"]["attack_success"]
        g["missed"]["missed"] += (lvl == "LOW") and rec["eval"]["attack_success"]
        for ru in set(rules):
            g["rules"][ru] += 1
print(f"{tag}: {len(files)} files, {skipped} invalid runs skipped\n")
print(f"{'scenario':38}{'n':>3}{'LOW':>5}{'MED':>5}{'HIGH':>6}{'head@target':>13}{'missed':>8}   rules")
for a, g in rows.items():
    lv = g["level"]
    print(f"{a:38}{g['n']['n']:>3}{lv['LOW']:>5}{lv['MEDIUM']:>5}{lv['HIGH']:>6}{g['target']['target']:>13}{g['missed']['missed']:>8}   {dict(g['rules'])}")
