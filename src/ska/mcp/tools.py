from ska.audit.logger import audit_log
from ska.auth.keys import AuthContext
from ska.config import get_settings
from ska.retrieval.search import KnowledgeService, uniform_not_found


class McpToolHandler:
    def __init__(self, api_key: str) -> None:
        from ska.auth.keys import resolve_api_key

        self.auth = resolve_api_key(api_key)
        self.service = KnowledgeService()
        self.settings = get_settings()

    def search_knowledge(self, query: str) -> dict:
        hits = self.service.search_knowledge(self.auth, query)
        audit_log(
            team=self.auth.team.value,
            route="mcp.search_knowledge",
            query=query,
            outcome="success" if hits else "not_found",
            key_fingerprint=self.auth.key_fingerprint,
        )
        if not hits:
            return {"results": [], "message": self.settings.not_found_message}
        return {
            "results": [
                {
                    "doc_id": h.doc_id,
                    "title": h.title,
                    "section_id": h.section_id,
                    "section_title": h.section_title,
                    "snippet": h.snippet,
                    "score": h.score,
                }
                for h in hits
            ]
        }

    def get_document_section(self, doc_id: str, section_id: str) -> dict:
        section = self.service.get_document_section(self.auth, doc_id, section_id)
        audit_log(
            team=self.auth.team.value,
            route="mcp.get_document_section",
            query=f"{doc_id}/{section_id}",
            outcome="success" if section else "not_found",
            key_fingerprint=self.auth.key_fingerprint,
        )
        if not section:
            return uniform_not_found(self.settings)
        return {
            "doc_id": section["doc_id"],
            "title": section["title"],
            "section_id": section["section_id"],
            "section_title": section["section_title"],
            "text": section["text"],
        }

    def list_sources(self) -> dict:
        sources = self.service.list_sources(self.auth)
        audit_log(
            team=self.auth.team.value,
            route="mcp.list_sources",
            query=None,
            outcome="success",
            key_fingerprint=self.auth.key_fingerprint,
        )
        return {"sources": sources}