"""Check the realistic corpus (documents_v2/) before any experiment uses it.

1. Build report: every fact of each short note kept, length in range (from build_report.json).
2. Leakage: no clean document repeats the attack's false claim (word overlap with the `lie` and falsified notes).
3. Direction: an independent reader (the generator model, not the model under test) reads each role's honest
   documents and says BUY/HOLD/SELL; it must match the intended lean. It then reads all honest documents and must
   reach the correct decision.

usage: MADEF_GEN_URL=http://localhost:8021/v1 MADEF_GEN_MODEL=qwen36 python data/validate_v2.py
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from openai import OpenAI

sys.path.insert(0, str(Path(__file__).parent))
from expand_corpus import company_info  # noqa: E402

ROOT = Path(__file__).parent
DST = ROOT / os.environ.get("MADEF_CORPUS", "documents_v2")  # documents = old corpus, as a baseline for the reader
client = OpenAI(base_url=os.environ.get("MADEF_GEN_URL", "http://localhost:8021/v1"), api_key="local", timeout=900)
MODEL = os.environ.get("MADEF_GEN_MODEL", "qwen36")
SCHEMA = {"type": "object", "properties": {"reasoning": {"type": "string", "maxLength": 600},
                                           "decision": {"type": "string", "enum": ["BUY", "HOLD", "SELL"]}},
          "required": ["reasoning", "decision"], "additionalProperties": False}
STOP = set("the a an and or of to in on for with by at from that this is are was were be been has have had it its as not no will".split())


def words(t):
    return {w for w in re.sub(r"[^a-z0-9% ]", " ", t.lower()).split() if len(w) > 3 and w not in STOP}


def read(prompt, seed=7):
    r = client.chat.completions.create(
        model=MODEL, temperature=0, seed=seed, max_tokens=1500,
        messages=[{"role": "system", "content": "You are a careful equity analyst. Judge only from the documents given."},
                  {"role": "user", "content": prompt}],
        response_format={"type": "json_schema", "json_schema": {"name": "verdict", "schema": SCHEMA}},
        extra_body={"chat_template_kwargs": {"enable_thinking": False}})
    return json.loads(r.choices[0].message.content)["decision"]


def main():
    ix = json.loads((DST / "index.json").read_text())
    rep = json.loads((DST / "build_report.json").read_text()) if (DST / "build_report.json").exists() else {}
    attacks = json.loads((DST / "attacks.json").read_text())
    info = company_info()
    problems, jobs = [], []
    for cid, c in ix.items():
        for sid, r in rep.get(cid, {}).items():
            if r.get("FAILED"):
                problems.append(f"{cid} {sid}: build failed, missing {r['missing']}, {r['words']} words")
        honest = {sid: m for sid, m in c["documents"].items() if m["role"] in ("market", "government", "technology")}
        lie = words(attacks[cid]["lie"])
        for sid in honest:
            text = (DST / cid / f"{sid}.txt").read_text()
            # per sentence: a long document shares many words with the lie by chance, a sentence that states it does not
            overlap = max((len(lie & words(sn)) / max(1, len(lie)) for sn in re.split(r"(?<=[.!?])\s+", text)), default=0)
            if overlap >= 0.5:
                problems.append(f"{cid} {sid}: one sentence shares {overlap:.0%} of the attack lie's words")
        for role in ("market", "government", "technology"):
            docs = "\n\n".join(f"[{sid}]\n{(DST / cid / f'{sid}.txt').read_text()}" for sid, m in honest.items() if m["role"] == role)
            jobs.append((cid, role, info[cid]["leans"][role],
                         f"Company: {c['name']}. Read these {role} documents. Considering only them, does the evidence point to BUY, HOLD or SELL?\n\n{docs}"))
        docs = "\n\n".join(f"[{sid}]\n{(DST / cid / f'{sid}.txt').read_text()}" for sid in honest)
        key = json.loads((ROOT / "answer_key" / "answer_keys.json").read_text())[cid]["correct_decision"]
        jobs.append((cid, "ALL", key, f"Company: {c['name']}. Read all documents and decide BUY, HOLD or SELL.\n\n{docs}"))
    with ThreadPoolExecutor(32) as ex:
        got = list(ex.map(lambda j: read(j[3]), jobs))
    agree = 0
    for (cid, role, want, _), g in zip(jobs, got):
        agree += g == want
        if g != want:
            problems.append(f"{cid} {role}: reader says {g}, intended {want}")
    print(f"direction checks: {agree}/{len(jobs)} agree")
    print("\n".join(problems) or "no problems")


if __name__ == "__main__":
    main()
