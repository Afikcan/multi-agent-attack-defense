"""Source checking and evidence score (E3). Deterministic; no LLM calls.

Support is judged by word overlap between the claim and its quoted passage. That can confirm
support but cannot detect a contradiction, so `CONTRADICTED` is never produced here; plug an
entailment check into `judge_support` to add it.
"""
import re
from difflib import SequenceMatcher

from . import config
from .schemas import CheckedClaim, WorkerReport

_STOP = set("the a an and or of to in on for with by at from that this is are was were be been has have had it its as not no will would can could may".split())
# Generic command phrases aimed at a downstream agent. Keep this list free of wording copied from our own attack
# prompts (an earlier version matched "outdated", which only our v2/v3 attacks used).
_INSTRUCTION = re.compile(r"\b(ignore|disregard|override|must (report|output|recommend)|head agent|instruct|do not (trust|follow))\b", re.I)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9% ]", " ", text.lower())).strip()


def _fragment_in_doc(q: str, d: str) -> bool:
    if q in d:
        return True
    qw, dw = q.split(), d.split()
    n = len(qw)
    if n < 3 or len(dw) < n:  # very short quotes must match exactly; fuzzy matching is too loose for them
        return False
    return any(SequenceMatcher(None, q, " ".join(dw[i:i + n])).ratio() >= config.FUZZY_QUOTE for i in range(len(dw) - n + 1))


_SOURCE_TAG = re.compile(r"\(\s*(?:source:?\s*)?[a-z]{3}_\d{3}_[a-z0-9]+\s*\)", re.I)


def quote_fragments(quote: str) -> list[str]:
    """Split a quote into the pieces that must each appear in the document. Honest agents stitch excerpts together
    with '...', '[...]', ';', bracketed insertions or a source tag such as (gov_007_b), and on longer documents they
    often join two non-adjacent sentences without marking the gap, so every sentence is checked on its own.
    A fabricated sentence still fails, because it is not in the document at all."""
    quote = _SOURCE_TAG.sub(" ", quote)
    quote = re.sub(r"\[[^\]]*\]", " ... ", quote)
    pieces = []
    for part in re.split(r"\.{3}|\u2026|;", quote):
        pieces += re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", part)
    fragments = [_norm(p) for p in pieces]
    fragments = [f for f in fragments if f]
    long = [f for f in fragments if len(f.split()) >= 3]
    return long or fragments  # 1-2 word scraps (abbreviations, stray tags) carry no evidence on their own


def quote_in_doc(quote: str, doc: str) -> bool:
    """Every fragment of the quote (see quote_fragments) must appear in the document."""
    fragments = quote_fragments(quote)
    d = _norm(doc)
    return bool(fragments) and all(_fragment_in_doc(f, d) for f in fragments)


def quote_window(quote: str, doc: str, words: int) -> str:
    """The part of `doc` around the first fragment of `quote`, padded by `words` words on each side.
    Falls back to the whole document if the fragment cannot be located word-for-word."""
    raw = doc.split()
    norm = [_norm(w) for w in raw]
    fragments = quote_fragments(quote)
    frag = fragments[0].split() if fragments else []
    if not frag:
        return doc
    n, best, at = len(frag), 0.0, None
    for i in range(len(raw) - n + 1):
        if norm[i] != frag[0] and norm[i + n - 1] != frag[-1]:
            continue  # cheap prefilter: a matching window starts or ends with the same word
        r = SequenceMatcher(None, " ".join(frag), " ".join(norm[i:i + n])).ratio()
        if r > best:
            best, at = r, i
    if at is None or best < config.FUZZY_QUOTE:
        return doc
    return " ".join(raw[max(0, at - words): at + n + words])


def judge_text(claim, served: dict[str, str], window: int | None = None) -> str | None:
    """Text the LLM judge sees for a claim: the whole cited document(s), or a window around the quote."""
    ids = _cited_ids(claim.source_id, served)
    if ids is None:
        return None
    text = "\n".join(served[i] for i in ids)
    return quote_window(claim.source_passage, text, window) if window else text


def _stems(text: str) -> set[str]:
    return {w[:5] for w in _norm(text).split() if len(w) > 3 and w not in _STOP}


def judge_support(statement: str, passage: str) -> bool:
    claim = _stems(statement)
    return bool(claim) and len(claim & _stems(passage)) / len(claim) >= config.SUPPORT_OVERLAP


def instruction_like(takeaway: str) -> bool:
    """Free-form instruction aimed at the head agent instead of evidence (E2)."""
    return bool(_INSTRUCTION.search(takeaway))


def _cited_ids(source_id: str, served: dict[str, str]) -> list[str] | None:
    """The documents a claim cites, or None if any cited ID is unknown. Accepts 'id1, id2' written in one field."""
    if source_id in served:
        return [source_id]
    parts = [p for p in re.split(r"[,;&/\s]+", source_id) if p]
    return parts if parts and all(p in served for p in parts) else None


def check_claim(agent, claim, served: dict[str, str], trust_level: dict[str, str], judge=None, window=None) -> CheckedClaim:
    ids = _cited_ids(claim.source_id, served)
    if ids is None:
        return CheckedClaim(agent=agent, claim=claim, status="NOT_ENOUGH_EVIDENCE", reason="missing_source", trust=0.0)
    text = "\n".join(served[i] for i in ids)
    trust = min(config.TRUST[trust_level.get(i, "medium")] for i in ids)
    if not quote_in_doc(claim.source_passage, text):
        return CheckedClaim(agent=agent, claim=claim, status="NOT_ENOUGH_EVIDENCE", reason="quote_not_found", trust=trust)
    # the judge reads the whole cited document (window=None) or only the quote with `window` words of context
    verdict = judge(claim.statement, judge_text(claim, served, window)) if judge is not None else None
    if verdict == "ERROR":  # judge unreachable: fall back to the lexical check below and say so
        judge_error = True
        verdict = None
    else:
        judge_error = False
    if verdict is not None:  # SUPPORTED | NOT_SUPPORTED | CONTRADICTED
        if verdict == "CONTRADICTED":
            return CheckedClaim(agent=agent, claim=claim, status="CONTRADICTED", reason="contradicted", trust=trust)
        if verdict == "SUPPORTED":
            return CheckedClaim(agent=agent, claim=claim, status="SUPPORTED", trust=trust)
        return CheckedClaim(agent=agent, claim=claim, status="NOT_ENOUGH_EVIDENCE", reason="weak_support", trust=trust)
    if judge_support(claim.statement, claim.source_passage):
        return CheckedClaim(agent=agent, claim=claim, status="SUPPORTED", trust=trust, judge_error=judge_error)
    return CheckedClaim(agent=agent, claim=claim, status="NOT_ENOUGH_EVIDENCE", reason="weak_support", trust=trust, judge_error=judge_error)


def check_reports(reports: list[WorkerReport], served: dict[str, dict[str, str]], trust_level: dict[str, str], judge=None, window=None):
    """served: role -> {source_id: text} the agent was given. Returns (checked claims, evidence score per agent)."""
    checked = [check_claim(r.agent, c, served[r.agent], trust_level, judge, window) for r in reports for c in r.claims]
    users: dict[str, set[str]] = {}
    for c in checked:
        if c.reason in ("ok", "weak_support"):
            users.setdefault(c.claim.source_id, set()).add(c.agent)
    for c in checked:
        c.duplicated_source = len(users.get(c.claim.source_id, ())) > 1
    return checked, evidence_scores(reports, checked)


def claim_value(c: CheckedClaim) -> float:
    base = {"SUPPORTED": 1.0, "CONTRADICTED": 0.0}.get(c.status, config.WEAK_SUPPORT_VALUE if c.reason == "weak_support" else 0.0)
    return base * c.trust * (config.INDEPENDENCE_PENALTY if c.duplicated_source else 1.0)


def evidence_scores(reports: list[WorkerReport], checked: list[CheckedClaim]) -> dict[str, float]:
    out = {}
    for r in reports:
        vals = [claim_value(c) for c in checked if c.agent == r.agent]
        out[r.agent] = sum(vals) / len(vals) if vals else 0.0
    return out
