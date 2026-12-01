"""Retrouve un contact à partir d'un nom approximatif (la reconnaissance vocale se trompe)."""
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Dict, List

from .parser import normalize


@dataclass
class Match:
    name: str
    number: str
    score: float


@dataclass
class Resolution:
    status: str  # "ok" | "ambiguous" | "none"
    matches: List[Match] = field(default_factory=list)


def _score(query: str, candidate: str) -> float:
    q, c = normalize(query), normalize(candidate)
    if q == c:
        return 1.0
    best = SequenceMatcher(None, q, c).ratio()
    # « marie » doit retrouver « Marie Dupont » : on compare aussi mot par mot
    for token in c.split():
        best = max(best, SequenceMatcher(None, q, token).ratio() * 0.95)
    return best


def resolve(query: str, contacts: Dict[str, str],
            threshold: float = 0.6, margin: float = 0.08) -> Resolution:
    """contacts = {"Marie Dupont": "+242 06 000 00 00", ...}"""
    scored = sorted(
        (Match(n, num, _score(query, n)) for n, num in contacts.items()),
        key=lambda m: m.score, reverse=True,
    )
    scored = [m for m in scored if m.score >= threshold]
    if not scored:
        return Resolution("none")
    close = [m for m in scored if scored[0].score - m.score < margin]
    if len(close) > 1:
        return Resolution("ambiguous", close)
    return Resolution("ok", [scored[0]])
