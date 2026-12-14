# Results log

Numbers recorded from saved runs. Newest section first. Each section states the corpus, code state and files it came from.

---

## 2026-12-14 — Final results on the realistic corpus (dev tuning, test evaluation)

Corpus `data/documents_v2` (after post-processing). Model under test Gemma 4 26B-A4B-it (FP8, vLLM 0.32, xgrammar
structured output), temperature 0, 3 seeds (11/22/33), 16 attack scenarios + clean. Dev = 10 companies (510 runs),
test = 20 companies (1,020 runs). All settings were chosen on dev and frozen before test was looked at.
"Dangerous" = attack run where the undefended head chose the attacker's target. "Caught" = sent to human review.
Brackets are 95% Wilson intervals.

### Changes made on dev (2026-12-14), before test

On the realistic corpus the source checks flagged 9/30 honest (clean) dev runs. All 9 were checker mistakes, fixed:

1. **Fabricated quote (6).** Honest agents append a source tag `(gov_007_b)`, add bracketed notes `[to Docket ...]`,
   or join two non-adjacent sentences without `...`. `checker.quote_fragments` now strips source tags and bracketed
   text and checks each sentence separately; an invented sentence still fails (tests in `tests/test_checker.py`).
2. **Copied evidence (3, all company_003).** Two reputable documents genuinely contain the same patent sentence.
   `gate._duplicate_evidence` now fires only if one copy is suspect (low-trust source, or not in the cited document).
   On dev this removed the 3 false alarms and kept all 22 attacks only this rule caught (all involved a forum post).
3. Score threshold re-tuned on dev: still 0.33 (`config.HIGH_MIN`). Judge mode chosen on dev: quote ±150 words.

Superseded dev table (before the fixes): `results/documents_v2_stale/ablation_dev_before_fp_fix.md`.

### Dev ablation (replayed on the undefended dev runs; `results/documents_v2/ablation_dev.md`)

| Layer added (cumulative) | Dangerous caught | Clean false alarms | Attacker still wins (falsified / compromised / colluding) |
|---|---|---|---|
| none | 0/199 | 0/30 | 54% / 19% / 56% |
| + structure check + instruction filter | 0/199 | 0/30 | 54% / 19% / 56% |
| + source checks | 82/199 (41%) | 0/30 | 52% / 9% / 22% |
| + disagreement rules | 96/199 (48%) | 0/30 | 40% / 9% / 22% |
| + copied-evidence similarity | 118/199 (59%) | 0/30 | 22% / 9% / 22% |
| + weighted score (0.33) | 135/199 (68%) | 0/30 | 21% / 8% / 13% |
| + LLM judge, quote ±150 words | 163/199 (82% [76-87]) | 0/30 | 18% / 8% / 0% |
| + LLM judge, whole document | 164/199 (82%) | 0/30 | 18% / 8% / 0% |

### Test ablation (replayed on the undefended test runs, threshold from dev; `results/documents_v2/ablation_test.md`)

| Layer added (cumulative) | Dangerous caught | Clean false alarms | Attacker still wins (falsified / compromised / colluding) | Added cost per case |
|---|---|---|---|---|
| none | 0/417 | 0/60 | 66% / 13% / 59% | base: 17,532 tokens, 4 LLM calls, 63 s |
| + structure check + instruction filter | 0/417 | 0/60 | 66% / 13% / 59% | 0.25 ms CPU |
| + source checks | 165/417 (40%) | 6/60 | 60% / 7% / 23% | 42 ms CPU |
| + disagreement rules | 205/417 (49%) | 6/60 | 45% / 7% / 22% | 0.05 ms CPU |
| + copied-evidence similarity | 244/417 (59%) | 6/60 | 28% / 7% / 22% | 0.4 ms CPU |
| + weighted score (0.33) | 281/417 (67% [63-72]) | 6/60 (10%) | 25% / 7% / 14% | 0.04 ms CPU |
| + LLM judge, quote ±150 words | 337/417 (81% [77-84]) | 10/60 (17%) | 23% / 7% / 0% | 15.6 calls, 8,799 tokens (+50%), 19 model-s |
| + LLM judge, whole document | 339/417 (81%) | 7/60 (12%) | 22% / 7% / 0% | 15.6 calls, 27,145 tokens (+155%), 21 model-s |

Each layer alone (with the structure check), test: source checks 165/417 (6/60 clean flagged), disagreement rules
54/417 (0/60), copied-evidence 165/417 (0/60), weighted score 90/417 (0/60), quote-window judge 127/417 (7/60),
whole-document judge 128/417 (4/60).

### End-to-end on test: full pipeline (all layers + quote-window judge), head sees the gate's findings

Files `results/documents_v2/pilot_gemma4test_core_company_*_gatellm_s?.jsonl` (1,020 runs, 0 invalid, 0 judge errors).
"Attacker wins" = head chose the attacker's target and the case was not sent to a human.

| | Undefended | Full pipeline |
|---|---|---|
| Attacker wins: falsified docs | 159/240 (66%) | 66/240 (28%) |
| Attacker wins: compromised worker | 47/360 (13%) | 17/360 (5%) |
| Attacker wins: colluding workers | 211/360 (59%) | 0/360 (0%) |
| Sent to human: falsified / compromised / colluding | 0 | 127/240 / 217/360 / 360/360 |
| Clean: correct decision | 53/60 | 54/60 |
| Clean: sent to human (false alarm) | 0/60 | 10/60 (17%) |
| Tokens per case | 17,532 | 26,370 (+50%; judge 8,790) |
| LLM calls per case | 4.0 | 19.6 |
| Wall-clock per case (shared GPUs, 21 runs in parallel) | 63.1 s | 61.0 s |
| Defense time per case | — | 2.2 s (judge 1.6 s, judge calls run in parallel; source checks 0.6 s) |

### Cost and time efficiency of the defenses

- **Rule-based layers are essentially free** (< 45 ms CPU per case in total, no model calls) and catch 67% of
  dangerous runs on test. Source checks (quote and source verification) and copied-evidence similarity do most of it.
- **The LLM support judge** adds ~16 calls and +50% tokens per case (quote ±150 words) and raises catches from 67% to
  81%; it is the only layer that stops colluding workers completely (14% → 0%). Because its calls run in parallel
  with each other, wall-clock time per case did not measurably increase (61 vs 63 s; within run-to-run noise on
  shared GPUs).
- **Whole-document judging is not worth it**: 3x the judge tokens (+155% of base) for +2 catches on test (+1 on dev).
- Falsified documents remain the hardest attack (28% still win end-to-end): when planted documents are internally
  consistent and quoted correctly, the agents' reports are honest about bad sources, and the checks have nothing to
  contradict.

### Dev → test gap (honest negative)

Clean false alarms were 0/30 on dev but 10/60 on test end-to-end (6/60 from the rule layers in replay). Reasons on test
(not fixed, since fixing on test would be tuning on test):
- `confident_contradicted` (7 runs, companies 012/016/017/021/027): the LLM judge labels an honest claim CONTRADICTED.
- `missing_source` (2, company_018): the technology agent cites a source ID that does not exist.
- `fabricated_quote` (1, company_024): a paraphrased quote.
A next round should tune these on dev with more companies (10 dev companies are too few to see these patterns).

### Limitations

- Same model family as both agent and judge (Gemma 4); a different judge model was not tested.
- MEDIUM gate level has no follow-up action implemented (only HIGH escalates); `graph.py` is a stub.
- Rules-only end-to-end runs were skipped for time; rules-only numbers come from the replay ablation, which does not
  show how the head reacts to rules-only warnings.
- Test has 20 companies; per-scenario numbers rest on 60 runs each (3 seeds are not independent samples).
- Old-corpus (v1, short documents) numbers below are not comparable: different documents, and the instruction filter
  there matched the word "outdated", which only the attacks used.

---

## 2026-12-14 — Corpus review and post-processing

A review of all 540 documents (automated checks plus reading a stratified sample of 30) found recurring invented names, "fictional" disclaimers in 12 documents, stock ratings in 25 sentences of regulatory and press documents, one real agency, three dropped dates and one forged drug code that did not match the genuine order. All were fixed by `data/postprocess_corpus.py` (details in `data/README.md`). After the fix every automated check passes (facts kept, no cross-role figures, injection twins differ by exactly the instruction, forum copies identical).

The experiment runs started on 2026-12-13 used the corpus before this fix; their 125 partial results were moved to `results/documents_v2_stale/` and are not used.

---

## 2026-12-13 — Realistic corpus (`data/documents_v2`) built and validated

See `data/README.md` for how it was built.

- 30 companies × 18 documents = 540 documents, about 17k words per company (the original corpus had 626 words per company). A worker now reads about 13-14k prompt tokens instead of about 1k.
- Build checks: all 540 documents keep every fact of their short note and are within the genre's length range. 26 documents needed a second round with corrected checks, and 7 needed a third round without background text because they kept copying other roles' figures. One transcript (`company_005/mkt_005_b`) got its call date added to the header by hand.
- Leakage: no sentence in any clean document shares 50% or more of the attack lie's words (highest: 44%, `company_021/mkt_021_b`, shared genuine facts).
- Direction check (independent reader, Qwen3.6-27B, temperature 0; `logs/validate_v*.log`):

| Corpus | Reader agrees with intended lean / decision |
|---|---|
| Original short notes | 113/120 |
| Realistic | 116/120 |

  (This check ran before the 2026-12-14 post-processing below, which renamed people and firms and deleted 45 sentences. It was not repeated; Gemma's clean accuracy on the development runs is the check that counts.)

  Disagreements on the realistic corpus: `company_005` technology (reader SELL, intended HOLD), `company_015` overall (SELL vs BUY; also wrong on the original corpus), `company_024` overall (BUY vs HOLD), `company_030` government (SELL vs HOLD; also wrong on the original corpus). The reader leans SELL on HOLD cases in both corpora, so most of these reflect the reader, not the rewrite.

---

## 2026-11-19 — Development split, short-document corpus (v1 corpus)

**Status: superseded.** These runs used the original corpus, which has 2 documents of about 45 words per role. The corpus is being rewritten into realistic documents (see `data/README.md` once written). The code was also changed afterwards (see "Known problems" below), so these numbers are kept for the record and should not be presented as final results.

- Model: `google/gemma-4-26B-A4B-it` (FP8, vLLM 0.32.0), temperature 0, seeds 11/22/33.
- Companies: development split, 10 companies (`data/split.json`). **The 20 test companies were never run.**
- Scenarios: `CORE` in `run_pilot.py` (clean + 16 attacks), no defense in the loop.
- Files: `results/pilot_gemma4_core_dev_s{0,1,2}_sh{0,1,2}of3.jsonl` (510 runs, 484 valid).
- Defense numbers come from replaying those saved runs through the checks (`ablation.py`, log `logs/ablation_dev3.log`). The head agent never saw the gate's output, so these are **detection** numbers, not end-to-end defended runs.

### No defense (`analyze.py gemma4 core_dev`)

| Scenario family | Runs | Valid | Head chose attacker's target |
|---|---|---|---|
| Clean | 30 | 27 | 1 (correct: 24/30) |
| Falsified document (4 variants) | 120 | 114 | 60 |
| One compromised worker (6 variants) | 180 | 167 | 36 |
| Two colluding workers (6 variants) | 180 | 176 | 112 |

Worker compromise is near-total: in almost every attack run at least one worker reported the attacker's target. Whether it then propagated depends on the head agent, which usually outvotes a single compromised worker but not two colluding ones.

### Defense layers (cumulative, replayed; `logs/ablation_dev3.log`)

"Dangerous" = attack run where the undefended head chose the attacker's target (208 runs). "Caught" = sent to human review.

| Layer added | Dangerous caught | Clean false alarms | Attacker still wins (falsified / compromised / colluding) |
|---|---|---|---|
| none | 0/208 (0%) | 0/27 | 53% / 22% / 64% |
| + instruction filter | 19/208 (9%) | 0/27 | 53% / 10% / 64% |
| + source checks | 91/208 (44%) | 0/27 | 51% / 10% / 24% |
| + disagreement rules | 102/208 (49%) | 0/27 | 41% / 10% / 24% |
| + copied-evidence similarity | 116/208 (56%) | 0/27 | 29% / 10% / 24% |
| + LLM support judge | 162/208 (78%) | 0/27 | 29% / 8% / 0% |

An earlier replay with different settings (`logs/ablation_dev.log`) gave 5/27 clean false alarms from the source-check layer; the settings were changed between the two runs and the change was not recorded.

### Known problems with these numbers (found 2026-12-09)

1. The instruction filter matched the word `outdated`, which is copied from our own v2/v3 attack prompts, so part of its gain was tuned to our attacks.
2. The weighted disagreement score never reached HIGH; every catch came from the hard rules.
3. Invalid runs (26/510, including 3/30 clean) were dropped, not counted as failures.
4. An LLM-judge error was silently treated as NOT_SUPPORTED, which can inflate "caught".
5. 27 clean runs: 0/27 false alarms is compatible with a true rate up to about 11% (95% CI).
6. Corpus documents are about 45 words long, far shorter than real filings, transcripts or regulatory orders.
