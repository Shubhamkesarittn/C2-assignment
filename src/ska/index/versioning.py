from pathlib import Path

from ska.index.chunking import DocumentMeta, load_document


def _version_key(version: str) -> tuple[int, ...]:
    parts: list[int] = []
    for p in version.replace("_", ".").split("."):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts) if parts else (0,)


def select_current_documents(docs_dir: Path) -> list[Path]:
    """Keep one file per doc_id: prefer status=current, else highest version."""
    by_doc_id: dict[str, list[tuple[Path, DocumentMeta]]] = {}
    for path in sorted(docs_dir.glob("*.md")):
        meta, _ = load_document(path)
        by_doc_id.setdefault(meta.doc_id, []).append((path, meta))

    selected: list[Path] = []
    for doc_id, items in by_doc_id.items():
        current = [x for x in items if x[1].status.lower() == "current"]
        if current:
            selected.append(current[0][0])
            continue
        best = max(items, key=lambda x: _version_key(x[1].version))
        selected.append(best[0])
    return sorted(selected)