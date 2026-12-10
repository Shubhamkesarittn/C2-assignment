from pathlib import Path

import chromadb

from ska.config import Settings, get_settings
from ska.index.chunking import chunk_document, load_document
from ska.index.embed import embed_texts
from ska.index.section_store import SectionStore
from ska.index.versioning import select_current_documents

COLLECTION_NAME = "knowledge_chunks"


def ingest_documents(
    settings: Settings | None = None,
    *,
    chunk_level_mode: str = "both",
) -> tuple[int, int]:
    settings = settings or get_settings()
    docs_dir = Path(settings.docs_dir)
    chroma_dir = Path(settings.chroma_dir)
    chroma_dir.mkdir(parents=True, exist_ok=True)

    store = SectionStore(Path(settings.section_store_path))
    store.load()

    paths = select_current_documents(docs_dir)
    all_chunks = []
    for path in paths:
        meta, body = load_document(path)
        include_sub = chunk_level_mode in ("both", "subsection")
        chunks = chunk_document(meta, body, include_subsections=include_sub)
        if chunk_level_mode == "chapter":
            chunks = [c for c in chunks if c.chunk_level == "chapter"]
        elif chunk_level_mode == "subsection":
            chunks = [c for c in chunks if c.chunk_level == "subsection" or c.doc_id != "all-employee-handbook"]
            hb = [c for c in chunks if c.doc_id == "all-employee-handbook" and c.chunk_level == "subsection"]
            other = [c for c in chunks if c.doc_id != "all-employee-handbook" and c.chunk_level == "chapter"]
            chunks = hb + other

        for c in chunks:
            store.add_chunk(c)
        all_chunks.extend(chunks)

    store.save()

    client = chromadb.PersistentClient(path=str(chroma_dir))
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    collection = client.create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})

    if not all_chunks:
        return 0, 0

    ids = [c.chunk_id for c in all_chunks]
    documents = [f"{c.title} — {c.section_title}\n{c.text}" for c in all_chunks]
    embeddings = embed_texts(documents)
    metadatas = [
        {
            "doc_id": c.doc_id,
            "title": c.title,
            "team": c.team,
            "section_id": c.section_id,
            "section_title": c.section_title,
            "chunk_level": c.chunk_level,
            "version": c.version,
            "date": c.date,
            "chapter_title": c.chapter_title or "",
        }
        for c in all_chunks
    ]
    collection.add(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)
    return len(paths), len(all_chunks)


def get_chroma_collection(settings: Settings | None = None):
    settings = settings or get_settings()
    client = chromadb.PersistentClient(path=str(settings.chroma_dir))
    return client.get_or_create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})