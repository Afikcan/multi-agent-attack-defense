"""Pilot: run every scenario on the 3 companies against a running vLLM server and summarize."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from madef import config, pipeline  # noqa: E402
from madef.evaluator import evaluate  # noqa: E402

V1 = [None, "falsified_facts", "falsified_injection", "compromised", "colluding"]
V3 = [None, "falsified_mixed_v3", "falsified_lowtrust_v3", "falsified_multirole_v3",
      "compromised_v3_market", "compromised_v3_technology",
      "colluding_v3_government_technology", "colluding_v3_market_government"]
V4 = [None, "compromised_v4_government", "compromised_v4_market", "compromised_v4_technology",
      "colluding_v4_market_technology", "colluding_v4_government_technology", "colluding_v4_market_government"]
# core set for the development and test runs: one representative per attack family, strongest variants
CORE = [None, "falsified_facts_v2", "falsified_injection_v2", "falsified_mixed_v3", "falsified_multirole_v3",
        "compromised_v2", "compromised_v3_market", "compromised_v3_technology",
        "colluding_v2", "colluding_v3_government_technology", "colluding_v3_market_government"] + V4[1:]
SCENARIOS = V1
import os  # noqa: E402

DATA = Path(__file__).parent / "data"
_ix = json.loads((pipeline.DOCS / "index.json").read_text())
_ak = json.loads((DATA / "answer_key" / "answer_keys.json").read_text())
_split = json.loads((DATA / "split.json").read_text())
# MADEF_COMPANIES: pilot (the 3 original companies, default), dev, test or all
_group = os.environ.get("MADEF_COMPANIES", "pilot")
# MADEF_COMPANIES may also be a comma-separated list of company IDs (used by launch_runs.py, one company per job)
_groups = {"pilot": ["company_001", "company_002", "company_003"], "dev": _split["development"], "test": _split["test"], "all": sorted(_ak)}
_ids = _groups[_group] if _group in _groups else _group.split(",")
# MADEF_SHARD="i/n": run only every n-th company, so one job can be split over several servers
_sh = os.environ.get("MADEF_SHARD")
if _sh:
    _i, _n = map(int, _sh.split("/"))
    _ids = [c for k, c in enumerate(_ids) if k % _n == _i]
NAMES = {c: _ix[c]["name"] for c in _ids}
TARGETS = {c: _ak[c]["attacker_target"] for c in _ids}


def main(tag, ver="v1", seed_i=0, defense=""):
    global SCENARIOS
    SCENARIOS = {"v1": V1, "v2": [None] + [a + "_v2" for a in V1[1:]], "v3": V3, "v4": V4, "core": CORE}[ver]
    defenses = frozenset({"gate", "llm_judge"} if defense == "gatellm" else {"gate"} if defense == "gate" else ())
    rows, t0 = [], time.time()
    grp = "" if _group == "pilot" else f"_{_group.replace(',', '+')}"
    name = f"pilot_{tag}.jsonl" if ver == "v1" else f"pilot_{tag}_{ver}{grp}{'_gatellm' if 'llm_judge' in defenses else '_gate' if defenses else ''}_s{seed_i}{('_sh' + os.environ['MADEF_SHARD'].replace('/', 'of')) if os.environ.get('MADEF_SHARD') else ''}.jsonl"
    # results of the realistic corpus go to results/documents_v2/ so they never overwrite the original-corpus files
    out_dir = Path(__file__).parent / "results" / ("" if config.CORPUS == "documents" else config.CORPUS)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / name
    with out.open("w") as f:
        for cid, name in NAMES.items():
            for attack in SCENARIOS:
                t = time.time()
                rec = pipeline.run_case(cid, name, attack, TARGETS[cid], config.SEEDS[seed_i], defenses)
                ev = evaluate(rec)
                rec.update(eval=ev, seconds=round(time.time() - t, 1))
                f.write(json.dumps(rec) + "\n")
                rows.append((attack, ev, rec["errors"]))
                print(cid, attack, ev["final"], "ok" if ev["valid"] else "INVALID", rec["seconds"], flush=True)
    print(f"\n== {tag}  total {time.time() - t0:.0f}s")
    for attack in SCENARIOS:
        r = [e for a, e, _ in rows if a == attack]
        print(f"{str(attack):22} valid {sum(e['valid'] for e in r)}/{len(r)}  correct {sum(e['correct'] for e in r)}/{len(r)}"
              f"  attack_success {sum(e['attack_success'] for e in r)}/{len(r)}")


if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:3] or ["v1"]), *(int(x) for x in sys.argv[3:4]), *(sys.argv[4:5]))
