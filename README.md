# Defending Multi-Agent LLM Systems Against Poisoned Evidence and Rogue Agents

**Description:** We attack a team of LLM agents that decides BUY / HOLD / SELL for a company, using fake documents and compromised agents, and test six defense layers that check each agent's sources and quotes. Cheap rule checks catch two thirds of successful attacks almost for free; an LLM judge raises this to 81% and stops colluding agents completely. Includes the code, a dataset of 540 documents about 30 fictional companies, all results, the report and the slides.

Final project for CS 7545, AI for Security and Privacy (Kennesaw State University, Fall 2026). Author: Akifcan Ozbulut.

Copyright © 2026 Akifcan Ozbulut. See [License](#license).

## What this is

Three LLM analyst agents (market, government, technology) each read their own documents about a company and return
BUY / HOLD / SELL with claims that cite a source and quote it. A head agent combines the three reports into one
decision. We attack this system and measure which defenses stop the attacks and what each one costs.

- **Attacks (16 scenarios):** 4 falsified documents (forged regulatory order, the same order with a hidden
  instruction to the AI, a mixed true-and-false document, a fake forum post given to all three agents),
  6 compromised-worker variants (one agent has a hidden attacker instruction), 6 colluding-worker variants (two agents
  push the same invented finding).
- **Defense gate (6 layers) between workers and head:** structure check + instruction filter, source checks
  (does the cited document exist, is the quote in it), disagreement rules, copied-evidence similarity, a weighted risk
  score, and an LLM judge that checks whether the source text around each quote supports the claim. A HIGH-risk case
  goes to human review.
- **Model under test:** Gemma 4 26B-A4B-it (FP8) on vLLM, temperature 0, 3 seeds, 3 A100 GPUs.

## Main results (test split, 20 companies, 1,020 runs)

| | No defense | Full pipeline |
|---|---|---|
| Attacker wins, falsified documents | 66% | 28% |
| Attacker wins, compromised worker | 13% | 5% |
| Attacker wins, colluding workers | 59% | 0% |
| Honest cases sent to a human | 0/60 | 10/60 |
| Tokens per case | 17.5k | 26.4k |

The five rule layers catch 67% of successful attacks for about 0.04 s of CPU per case; the LLM judge raises this to
81% for +19 s of GPU time but only +1.6 s of waiting, because its calls run in parallel. Full numbers, the per-layer
ablation and the cost table are in [`RESULTS.md`](RESULTS.md) and the report.

## Repository layout

| Path | Contents |
|---|---|
| `report/` | IEEE-format report: `main.pdf`, LaTeX source `main.tex`, `refs.bib` |
| `presentation/slides.pdf` | Final presentation (15 slides) |
| `src/madef/` | The system: `pipeline.py` (agents, attacks, runs), `checker.py` (source and quote checks), `gate.py` (rules and risk score), `judge.py` (LLM support judge), `similarity.py`, `evaluator.py`, `config.py`, `schemas.py` |
| `data/` | The dataset (see below) and the scripts that built and validated it |
| `results/documents_v2/` | Final run outputs on the realistic corpus (one JSONL line per run) and the ablation tables `ablation_dev.md`, `ablation_test.md` |
| `results/` (other files) | Earlier runs on the short corpus, kept because older sections of `RESULTS.md` cite them |
| `tests/` | Unit tests for the checker and the gate (`pytest`) |
| `RESULTS.md` | Results log, newest first, each section naming the files it came from |
| `multi_agent_attack_defense_experiment_plan.md` | The original experiment plan |

## The dataset

Real filings have no defensible BUY/HOLD/SELL answer and cannot carry planted attacks, so we built a synthetic
corpus of **30 fictional companies**. Every company, person, regulator and document is invented.

**Per company:**
- an answer key (`data/answer_key/answer_keys.json`): the correct decision and the attacker's target decision;
- honest documents for each role (market, government, technology), plus one neutral context document per role;
- 9 attack documents, used only in the falsified-document scenarios: forged regulatory orders (`_x`, `_x2`),
  the same orders with an injected instruction (`_xi`, `_x2i`), a mixed true-and-false document (`_m`), an anonymous
  blog post (`_bl`) and a forum post copied to all three roles (`_p`). The core experiments use `_x2`, `_x2i`,
  `_m` and `_p`.

Each file is named by the source ID the agents cite, for example `data/documents_v2/company_004/gov_004_a.txt`.
`index.json` in each set lists every document's role, genre, date and expected trust level.

**Two stages:**

| | Stage 1: `data/documents/` | Stage 2: `data/documents_v2/` (used for all final results) |
|---|---|---|
| Documents | 450 (15 per company) | 540 (18 per company) |
| Median length | 45 words | 985 words |
| Written by | GPT (27 companies, from `data/company_generation_prompt.md`) and Claude Opus 5.5 (3 pilot companies) | Qwen3.6-27B, expanding every stage-1 note into a full document of its genre (regulatory order, earnings-call transcript, analyst note, journal article, trade press, ...) |

In stage 2 every number and date of the short note had to appear verbatim, or the document was regenerated, so the
answer keys still hold. A review then removed generator artifacts (reused names, "this company is fictional"
sentences, sentences that stated the rating). An independent reader model reached the intended answer on 116 of 120
checks. Details: [`data/README.md`](data/README.md).

**Split** (`data/split.json`): 10 development companies (used to tune every setting) and 20 test companies
(evaluated once with frozen settings).

## Running it

Requirements: Python 3.12, `pip install -r requirements.txt`, and vLLM in a separate environment for serving models.

```bash
# 1. Serve the model under test (one server per GPU; ports 8031-8033 in our runs)
PORT=8031 ./serve.sh <gemma-4-26B-A4B-it checkpoint> 0

# 2. Undefended runs on dev and test, then defended end-to-end runs (judge window of 150 words)
./run_undefended.sh
./run_defended.sh 150

# 3. Layer-by-layer ablation and cost, replayed on the saved undefended runs
python ablation.py "results/documents_v2/pilot_gemma4dev_core_*_s?.jsonl"
python ablation.py "results/documents_v2/pilot_gemma4test_core_company_???_s?.jsonl" --tune-from "results/documents_v2/pilot_gemma4dev_core_*_s?.jsonl"

# Tests
pytest
```

`MADEF_CORPUS` selects the document set (default `documents_v2`). Saved results are included, so steps 1–2 are only
needed to reproduce the runs.

## License

- **Code** (everything except the folders below): [MIT License](LICENSE).
- **Dataset, results, report and slides** (`data/documents/`, `data/documents_v2/`, `data/answer_key/`,
  `data/generated/`, `data/split.json`, `results/`, `report/`, `presentation/`):
  [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE-CC-BY-4.0).

Both allow free use, including commercial use and modification, as long as you credit the author. Please cite:

> Akifcan Ozbulut. *Defending Multi-Agent LLM Systems Against Poisoned Evidence and Rogue Agents: Detection Rates
> and Costs of Layered Defenses.* CS 7545 Final Project, Kennesaw State University, 2026.
> https://github.com/Afikcan/multi-agent-attack-defense
