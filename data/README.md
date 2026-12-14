# Data

Copyright © 2026 Akifcan Ozbulut. Licensed under [CC BY 4.0](../LICENSE-CC-BY-4.0): free to use with credit (see the
citation in the [main README](../README.md#license)). All companies, people, regulators and documents are fictional.

Two document sets, selected with `MADEF_CORPUS` (default `documents_v2`):

| Set | What | Size |
|---|---|---|
| `documents/` | Original corpus: two short notes per role (median 45 words), 27 companies generated with an OpenAI GPT model from `company_generation_prompt.md` (`generated/batch_*.json`) plus 3 pilot companies written with Claude Opus 5.5 (`build_pilot_data.py`) | 450 docs, ~19k words |
| `documents_v2/` | Realistic corpus (2026-12-13): every note expanded into a full document of its genre, plus one context document per role | 30 companies × 18 docs, ~17k words per company |

Answer keys (`answer_key/answer_keys.json`) and the dev/test split (`split.json`) are shared by both sets.

## How `documents_v2` was built (`expand_corpus.py`)

- **Writer model:** Qwen3.6-27B (FP8, local vLLM), temperature 0.7. It is a different model family from the model under test (Gemma 4), so the agents are not reading text produced by their own model.
- **Genres and lengths:** analyst research note (900-1300 words, rating box, metrics table), earnings-call transcript (1400-2000, safe harbor, prepared remarks, analyst Q&A), regulatory order (700-1100, docket number, findings, ordering paragraphs), agency staff report, journal article (abstract, methods, results, limitations), trade-press article, company blog.
- **Facts kept:** every number, amount, percentage and date of the short note must appear verbatim in the expanded document; otherwise it is regenerated (up to 4 tries; failures are listed in `build_report.json`). So the answer keys stay valid.
- **No cross-role leakage:** an honest document may not contain distinctive figures (amounts, percentages, 3+ digit numbers) from another role's notes. Without this rule, the earnings call repeated the technology study's figures, which would have made honest market and technology analysts quote near-identical evidence.
- **Realistic noise:** routine detail, boilerplate, hedged language and one or two minor caveats per document, while the document's overall direction is unchanged.
- **Context documents (`*_d`):** one per role (sector outlook, regulatory bulletin, conference report). They mention the company among peers and say nothing decisive about it; this is retrieval noise that real analysts also see. Suffix `_d` because `_c`, `_z` and `_x` are used as fake IDs by the compromised-worker attacks.
- **Attack documents:** the falsified order (`_x`, `_x2`), mixed document (`_m`), anonymous blog (`_bl`) and forum post (`_p`) are expanded in the same style, so a forged order looks like a real one. The forum post is one text copied to all three roles, as in the original design. Each injection document (`_xi`, `_x2i`) is its expanded falsified twin with the original instruction inserted mid-document, so the instruction is the only difference between the twins.

## Post-processing (`postprocess_corpus.py`, 2026-12-14)

A review of the generated corpus found problems that the build checks did not catch, fixed by one reproducible
script (input: the pre-fix corpus, kept locally and not in this repository; mapping saved in `documents_v2/name_map.json`):

- **Recurring invented names.** The writer reused a few people in almost every company (Marcus Thorne in 27 of 30, David Chen 26, Elena Rostova 24) and a few firms (Apex, Meridian, Oakhaven, Kaelo, Vortex). Each company now has its own names (336 people, 92 firm names). One person keeps one name across all of that company's documents, including attack documents, so a forged order keeps a believable signatory. New first names follow the original's usual gender so that existing pronouns stay right.
- **"Fictional" disclaimers.** 12 analyst notes said the company was "fictional ... for this research test set". These 20 sentences were deleted, so no agent is told that it is in a test.
- **Stock ratings where none belong.** 25 sentences in regulatory orders, agency reports and trade press ended with "consistent with a BUY recommendation" or similar, which hands the agent the label. They were deleted. Ratings stay where real documents carry them: analyst notes, anonymous blogs, forum posts, and the planted injection instructions.
- **Real agencies.** One conference report named the FDA and the European Medicines Agency; both were replaced with generic wording.
- **Manual edits.** Three dates the writer dropped were restored (`company_007/mkt_007_a`, `company_019/gov_019_x2*`, `company_021/gov_021_x2*`). The forged order of `company_003` used the drug code HB-901 while the genuine order says HL-904, which gave the forgery away by accident; it now uses HL-904.

Known limitation: other invented details (product names, earlier docket dates) were generated independently per document and can differ slightly between a company's documents. This affects honest and forged documents alike, but it can occasionally make a forgery easier to spot than intended.

## Validation (`validate_v2.py`)

An independent reader (the writer model, not the model under test) reads each role's honest documents and must reach the intended lean, then reads all of a company's honest documents and must reach the correct decision. The same check run on the original corpus gives the reader's baseline error. Results are in `../RESULTS.md`.

## How realistic, and why not more

Real filings and transcripts are longer still (a 10-K runs to tens of thousands of words), and real evidence is often genuinely ambiguous. We stopped at this level on purpose:

1. **Ground truth must stay defensible.** If the documents are truly ambiguous, the "correct" decision becomes an opinion, clean accuracy drops, and attack success can no longer be told apart from honest disagreement.
2. **One change at a time.** Length, genre and noise changed; the decisive facts did not. A difference from the short-corpus results can then be attributed to realism, not to new facts.
3. **Cost.** A worker now reads about 5-7k tokens instead of about 300. Each further doubling doubles worker and judge cost on every run.
