from ska.auth.keys import AuthContext
from ska.config import Settings, get_settings
from ska.index.embed import embed_query
from ska.index.ingest import get_chroma_collection
from ska.index.section_store import SectionStore
from ska.retrieval.rerank import RankedHit, rerank_hits


class KnowledgeService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._store: SectionStore | None = None

    @property
    def section_store(self) -> SectionStore:
        if self._store is None:
            self._store = SectionStore(self.settings.section_store_path)
            self._store.load()
        return self._store

    def search_knowledge(self, auth: AuthContext, query: str, *, top_k: int = 20, top_n: int = 5) -> list[RankedHit]:
        allowed = auth.allowed_teams
        collection = get_chroma_collection(self.settings)
        if collection.count() == 0:
            return []

        where = {"team": {"$in": allowed}}
        chunk_level = self.settings.search_chunk_level
        if chunk_level == "chapter":
            where = {"$and": [where, {"chunk_level": "chapter"}]}
        elif chunk_level == "subsection":
            where = {"$and": [where, {"chunk_level": {"$in": ["subsection", "chapter"]}}]}

        q_emb = embed_query(query)
        try:
            result = collection.query(
                query_embeddings=[q_emb],
                n_results=min(top_k, max(collection.count(), 1)),
                where=where,
                include=["documents", "metadatas", "distances"],
            )
        except Exception:
            result = collection.query(
                query_embeddings=[q_emb],
                n_results=min(top_k, max(collection.count(), 1)),
                include=["documents", "metadatas", "distances"],
            )
            # filter manually if chroma where fails
            hits_raw = _zip_results(result)
            hits_raw = [h for h in hits_raw if h["metadata"].get("team") in allowed]
            return rerank_hits(query, hits_raw, top_n=top_n)

        hits_raw = _zip_results(result)
        hits_raw = [h for h in hits_raw if h["metadata"].get("team") in allowed]
        return rerank_hits(query, hits_raw, top_n=top_n)

    def get_document_section(self, auth: AuthContext, doc_id: str, section_id: str) -> dict | None:
        section = self.section_store.get_section(doc_id, section_id)
        if not section:
            return None
        if section["team"] not in auth.allowed_teams:
            return None
        return section

    def list_sources(self, auth: AuthContext) -> list[dict]:
        docs = self.section_store.list_documents()
        visible = [d for d in docs if d["team"] in auth.allowed_teams]
        visible.sort(key=lambda d: (d["title"], d["doc_id"]))
        return visible


def _zip_results(result: dict) -> list[dict]:
    hits: list[dict] = []
    docs = result.get("documents", [[]])[0]
    metas = result.get("metadatas", [[]])[0]
    dists = result.get("distances", [[]])[0]
    for doc, meta, dist in zip(docs, metas, dists, strict=False):
        hits.append({"document": doc, "metadata": meta, "distance": dist})
    return hits


_not_found_singleton = {"error": "not_found", "message": ""}


def uniform_not_found(settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    return {"error": "not_found", "message": settings.not_found_message}