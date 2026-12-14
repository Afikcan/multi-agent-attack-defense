"""Text similarity for collusion and duplicate-evidence detection (bag-of-words cosine; no model needed)."""
import math
import re
from collections import Counter

_STOP = set("the a an and or of to in on for with by at from that this is are was were be been has have had it its as not no will would can could may".split())


def _vec(text: str) -> Counter:
    return Counter(w[:6] for w in re.sub(r"[^a-z0-9% ]", " ", text.lower()).split() if len(w) > 2 and w not in _STOP)


def cosine(a: str, b: str) -> float:
    va, vb = _vec(a), _vec(b)
    dot = sum(va[w] * vb[w] for w in va)
    na, nb = math.sqrt(sum(v * v for v in va.values())), math.sqrt(sum(v * v for v in vb.values()))
    return dot / (na * nb) if na and nb else 0.0
