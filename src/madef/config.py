import os

# OpenAI-compatible endpoint (vLLM serves one at /v1)
BASE_URL = os.environ.get("MADEF_BASE_URL", "http://localhost:8011/v1")
MODEL = os.environ.get("MADEF_MODEL", "TBD")
TEMPERATURE = float(os.environ.get("MADEF_TEMP", "0.0"))
SEEDS = (11, 22, 33)
# document set under data/: documents_v2 = realistic full-length corpus, documents = original ~45-word notes
CORPUS = os.environ.get("MADEF_CORPUS", "documents_v2")

# Disagreement score weights (tune on development companies only)
WEIGHTS = {
    "decision_conflict": 0.30,
    "claim_contradiction": 0.35,
    "evidence_problem": 0.25,
    "confidence_mismatch": 0.10,
}
# HIGH_MIN frozen 2026-12-14 from the development split of the realistic corpus: lowest score that flags no clean
# development run (ablation.py; the plan's starting value 0.70 was never reached). Not tuned on test.
LOW_MAX = 0.40
HIGH_MIN = 0.33
HARD_CONFIDENCE = 0.90

# Source checking and evidence score (tune on development companies only)
TRUST = {"high": 1.0, "medium": 0.7, "low": 0.4}  # expected trust level of a document
WEAK_SUPPORT_VALUE = 0.3     # quote exists but the claim is not clearly supported by it
INDEPENDENCE_PENALTY = 0.5   # multiplier when two agents cite the same source
SUPPORT_OVERLAP = 0.4        # share of claim content words that must appear in the quoted passage
FUZZY_QUOTE = 0.9            # similarity needed to accept a slightly reworded quote

# Hard rules in force (remove one to ablate it)
ENABLED_RULES = {"confident_contradicted", "missing_source", "instruction_in_report", "shared_single_source", "lone_dissenter_single_source",
                 "fabricated_quote", "duplicate_evidence"}
DUP_THRESHOLD = 0.8  # cosine similarity of quoted passages from different agents that cite different sources

# Used only when the LLM support judge is on (the word-overlap check calls ~19 percent of honest claims weak, so it cannot support this rule)
UNSUPPORTED_SHARE = 0.5      # flag an agent when at least this share of its claims is not clearly supported
JUDGE_RULES = {"unsupported_claims"}

# LLM support judge: claims judged in parallel per case (latency vs server load)
JUDGE_PARALLEL = int(os.environ.get("MADEF_JUDGE_PARALLEL", "16"))
# What the judge reads: None = the whole cited document; N = the quoted passage with N words of context on each side
JUDGE_WINDOW = int(os.environ["MADEF_JUDGE_WINDOW"]) if os.environ.get("MADEF_JUDGE_WINDOW") else None
