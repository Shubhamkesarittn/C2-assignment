import json
from pathlib import Path
from typing import Any

from ska.index.chunking import SectionChunk


class SectionStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._sections: dict[str, dict[str, Any]] = {}
        self._documents: dict[str, dict[str, Any]] = {}

    def load(self) -> None:
        if not self.path.exists():
            self._sections = {}
            self._documents = {}
            return
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self._sections = data.get("sections", {})
        self._documents = data.get("documents", {})

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"sections": self._sections, "documents": self._documents}
        self.path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def add_chunk(self, chunk: SectionChunk) -> None:
        key = f"{chunk.doc_id}::{chunk.section_id}"
        self._sections[key] = {
            "doc_id": chunk.doc_id,
            "title": chunk.title,
            "team": chunk.team,
            "section_id": chunk.section_id,
            "section_title": chunk.section_title,
            "chunk_level": chunk.chunk_level,
            "text": chunk.text,
            "version": chunk.version,
        }
        self._documents[chunk.doc_id] = {
            "doc_id": chunk.doc_id,
            "title": chunk.title,
            "team": chunk.team,
            "version": chunk.version,
        }

    def get_section(self, doc_id: str, section_id: str) -> dict[str, Any] | None:
        return self._sections.get(f"{doc_id}::{section_id}")

    def list_documents(self) -> list[dict[str, Any]]:
        return list(self._documents.values())