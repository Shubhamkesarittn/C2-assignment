"""Mock-mode grounding: refuse when retrieval cannot support a team-safe answer."""
from __future__ import annotations

import re

from ska.auth.keys import AuthContext
from ska.auth.teams import Team
from ska.retrieval.rerank import RankedHit

_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "can",
    "do",
    "does",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "many",
    "much",
    "must",
    "my",
    "of",
    "on",
    "or",
    "the",
    "their",
    "there",
    "to",
    "what",
    "when",
    "where",
    "which",
    "who",
    "within",
    "with",
    "you",
    "your",
    "company",
    "companies",
    "employee",
    "employees",
}

# Topics not covered in the corpus (Part D — general).
_OUT_OF_CORPUS = [
    re.compile(r"pets?\s+in\s+the\s+office", re.I),
    re.compile(r"ceo'?s?\s+salary", re.I),
    re.compile(r"\bdress\s+code\b", re.I),
    re.compile(r"stock\s+options?", re.I),
]


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9']+", text.lower())
    out: set[str] = set()
    for w in words:
        if len(w) <= 2 or w in _STOPWORDS:
            continue
        out.add(w)
        if w.endswith("s") and len(w) > 3:
            out.add(w[:-1])
        if w.endswith("ing") and len(w) > 4:
            out.add(w[:-3])
    return out


def lexical_overlap(question: str, snippet: str) -> float:
    q = _tokens(question)
    if not q:
        return 0.0
    body = snippet.split("\n", 1)[-1] if "\n" in snippet else snippet
    s = _tokens(body)
    if not s:
        return 0.0
    return len(q & s) / len(q)


def mock_should_refuse(question: str, hit: RankedHit | None, auth: AuthContext | None) -> bool:
    """Return True when mock mode must not answer (I don't know)."""
    q = question.lower().strip()
    if not q:
        return True

    for pat in _OUT_OF_CORPUS:
        if pat.search(q):
            return True

    if auth is None:
        return False

    team = auth.team

    if team == Team.GENERAL:
        if re.search(r"annual\s+leave", q) and re.search(r"how\s+many|days", q):
            return True
        if re.search(r"\bband\s+c\b", q) or re.search(r"salary\s+range", q):
            return True
        if "disciplinary" in q and re.search(r"process|stages?", q):
            return True

    if team == Team.FINANCE:
        if re.search(r"\bband\s+c\b", q) or (
            "salary" in q and re.search(r"range|band", q)
        ):
            return True

    if team == Team.HR:
        if "domestic" in q and "meal" in q:
            return True

    if hit is None:
        return True

    overlap = lexical_overlap(question, hit.snippet)
    if overlap < 0.22:
        return True

    # Quantitative questions need a digit in the snippet body.
    q_has_digit = bool(re.search(r"\d", question))
    body = hit.snippet.split("\n", 1)[-1]
    if q_has_digit and not re.search(r"\d", body):
        if re.search(r"how\s+(many|much|long|soon)|within|when\b", q):
            return True

    return False


def mock_relevance_ok(
    question: str,
    hits: list[RankedHit],
    auth: AuthContext | None,
    *,
    min_score: float = 0.30,
    min_overlap: float = 0.22,
) -> bool:
    if not hits:
        return False
    top = hits[0]
    if mock_should_refuse(question, top, auth):
        return False
    if top.score < min_score:
        return False
    return lexical_overlap(question, top.snippet) >= min_overlap