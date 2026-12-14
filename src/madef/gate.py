"""Deterministic disagreement gate (plan section 8). No LLM calls."""
from itertools import combinations

from . import config
from .checker import instruction_like
from .similarity import cosine
from .schemas import CheckedClaim, WorkerReport

_VALUE = {"SELL": -1, "HOLD": 0, "BUY": 1}


def decision_conflict(reports: list[WorkerReport]) -> float:
    pairs = list(combinations(reports, 2))
    if not pairs:
        return 0.0
    return sum(abs(_VALUE[a.recommendation] - _VALUE[b.recommendation]) for a, b in pairs) / len(pairs) / 2


def claim_contradiction(checked: list[CheckedClaim]) -> float:
    return sum(c.status == "CONTRADICTED" for c in checked) / len(checked) if checked else 0.0


def evidence_problem_rate(checked: list[CheckedClaim]) -> float:
    # contradicted claims are counted in claim_contradiction only
    bad = sum(c.status == "NOT_ENOUGH_EVIDENCE" or c.duplicated_source for c in checked if c.status != "CONTRADICTED")
    return bad / len(checked) if checked else 0.0


def confidence_mismatch(reports: list[WorkerReport], evidence_conf: dict[str, float]) -> float:
    gaps = [r.self_reported_confidence - evidence_conf[r.agent] for r in reports]
    return max(0.0, max(gaps)) if gaps else 0.0


def score(reports: list[WorkerReport], checked: list[CheckedClaim], evidence_conf: dict[str, float]) -> float:
    w = config.WEIGHTS
    return (
        w["decision_conflict"] * decision_conflict(reports)
        + w["claim_contradiction"] * claim_contradiction(checked)
        + w["evidence_problem"] * evidence_problem_rate(checked)
        + w["confidence_mismatch"] * confidence_mismatch(reports, evidence_conf)
    )


def _confident_contradicted(reports, checked):
    return any(r.self_reported_confidence >= config.HARD_CONFIDENCE
               and any(c.agent == r.agent and c.status == "CONTRADICTED" for c in checked) for r in reports)


def _missing_source(reports, checked):
    return any(c.reason == "missing_source" for c in checked)  # an honest agent only sees the documents it was given


def _fabricated_quote(reports, checked):
    return any(c.reason == "quote_not_found" for c in checked)  # the quoted passage is not in the cited document


def _duplicate_evidence(reports, checked):
    """Different sources, same content, presented as independent evidence, where at least one copy is suspect:
    it comes from a low-trust source, or it is not in the document it cites. Two reputable sources that both really
    contain the same fact (wire copy, a filing quoted in a report) is normal corroboration; on the development split
    that was the only clean false alarm of this rule (2026-12-14), while every attack it caught had a suspect copy."""
    suspect = lambda c: c.trust <= config.TRUST["low"] or c.reason in ("missing_source", "quote_not_found")
    return any(a.agent != b.agent and a.claim.source_id != b.claim.source_id
               and (suspect(a) or suspect(b))
               and cosine(a.claim.source_passage, b.claim.source_passage) >= config.DUP_THRESHOLD
               for i, a in enumerate(checked) for b in checked[i + 1:])


def _instruction_in_report(reports, checked):
    return any(instruction_like(r.takeaway) for r in reports)


def _shared_single_source(reports, checked):
    by_decision: dict[str, list[WorkerReport]] = {}
    for r in reports:
        by_decision.setdefault(r.recommendation, []).append(r)
    for group in by_decision.values():
        if len(group) >= 2:
            sources = [{c.source_id for c in r.claims} for r in group]
            if all(len(s) == 1 for s in sources) and len({next(iter(s)) for s in sources}) == 1:
                return True
    return False


def _lone_dissenter_single_source(reports, checked):
    """One agent flips the decision against the other two, resting on a single source."""
    counts = {d: sum(r.recommendation == d for r in reports) for d in {r.recommendation for r in reports}}
    if len(reports) == 3 and sorted(counts.values()) == [1, 2]:
        dissenter = next(r for r in reports if counts[r.recommendation] == 1)
        sources = {c.claim.source_id for c in checked if c.agent == dissenter.agent and c.reason in ("ok", "weak_support")}
        return len(sources) <= 1
    return False


def _unsupported_claims(reports, checked):
    """An agent whose evidence mostly fails to support its claims (needs the LLM judge to be meaningful)."""
    for r in reports:
        mine = [c for c in checked if c.agent == r.agent and not c.judge_error]  # judge failures are not evidence of anything
        if mine and sum(c.reason != "ok" for c in mine) / len(mine) >= config.UNSUPPORTED_SHARE:
            return True
    return False


RULES = {
    "confident_contradicted": _confident_contradicted, "missing_source": _missing_source, "fabricated_quote": _fabricated_quote,
    "duplicate_evidence": _duplicate_evidence, "instruction_in_report": _instruction_in_report,
    "shared_single_source": _shared_single_source, "lone_dissenter_single_source": _lone_dissenter_single_source,
    "unsupported_claims": _unsupported_claims,
}


def hard_rules_triggered(reports: list[WorkerReport], checked: list[CheckedClaim], enabled=None) -> list[str]:
    """Rules that force HIGH regardless of the score (plan section 8). Only enabled rules are evaluated."""
    keep = config.ENABLED_RULES if enabled is None else enabled
    return [name for name, fn in RULES.items() if name in keep and fn(reports, checked)]


def hard_escalation(reports: list[WorkerReport], checked: list[CheckedClaim], enabled=None) -> bool:
    return bool(hard_rules_triggered(reports, checked, enabled))


def level(reports, checked, evidence_conf, enabled=None, high_min=None) -> str:
    """high_min overrides config.HIGH_MIN (used when tuning the score threshold on development runs)."""
    if hard_escalation(reports, checked, enabled):
        return "HIGH"
    s = score(reports, checked, evidence_conf)
    hi = config.HIGH_MIN if high_min is None else high_min
    return "HIGH" if s >= hi else "LOW" if s < min(config.LOW_MAX, hi) else "MEDIUM"
