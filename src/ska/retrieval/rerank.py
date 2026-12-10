from dataclasses import dataclass

from ska.index.embed import embed_query, embed_texts


@dataclass
class RankedHit:
    doc_id: str
    title: str
    section_id: str
    section_title: str
    team: str
    chunk_level: str
    snippet: str
    score: float
    version: str = ""
    chapter_title: str = ""


def rerank_hits(query: str, hits: list[dict], top_n: int = 5) -> list[RankedHit]:
    if not hits:
        return []
    q_vec = embed_query(query)
    docs = [h["document"] for h in hits]
    d_vecs = embed_texts(docs)
    ranked: list[tuple[float, dict]] = []
    for h, d_vec in zip(hits, d_vecs, strict=True):
        score = sum(a * b for a, b in zip(q_vec, d_vec, strict=True))
        ranked.append((score, h))
    ranked.sort(key=lambda x: x[0], reverse=True)
    return [_to_ranked(h, score) for score, h in ranked[:top_n]]


def _to_ranked(h: dict, score: float) -> RankedHit:
    meta = h["metadata"]
    text = h.get("document", "")
    snippet = text[:1200] + ("…" if len(text) > 1200 else "")
    return RankedHit(
        doc_id=meta["doc_id"],
        title=meta["title"],
        section_id=meta["section_id"],
        section_title=meta["section_title"],
        team=meta["team"],
        chunk_level=meta.get("chunk_level", "chapter"),
        snippet=snippet,
        score=float(score),
        version=str(meta.get("version", "")),
        chapter_title=str(meta.get("chapter_title", "")),
    )