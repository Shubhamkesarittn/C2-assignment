from dataclasses import dataclass, field
from pathlib import Path

import yaml

from ska.util import slugify


@dataclass
class DocumentMeta:
    title: str
    doc_id: str
    team: str
    date: str
    version: str
    status: str = "current"
    source_path: str = ""


@dataclass
class SectionChunk:
    doc_id: str
    title: str
    team: str
    date: str
    version: str
    section_id: str
    section_title: str
    chunk_level: str  # chapter | subsection
    text: str
    chunk_id: str = field(default="")
    chapter_title: str = ""  # handbook ## parent for ### chunks

    def __post_init__(self) -> None:
        if not self.chunk_id:
            self.chunk_id = f"{self.doc_id}::{self.section_id}::{self.chunk_level}"


def parse_front_matter(raw: str) -> tuple[dict, str]:
    if not raw.startswith("---"):
        return {}, raw
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return {}, raw
    meta = yaml.safe_load(parts[1]) or {}
    body = parts[2].lstrip("\n")
    return meta, body


def load_document(path: Path) -> tuple[DocumentMeta, str]:
    raw = path.read_text(encoding="utf-8")
    meta_dict, body = parse_front_matter(raw)
    meta = DocumentMeta(
        title=str(meta_dict.get("title", path.stem)),
        doc_id=str(meta_dict.get("doc_id", slugify(path.stem))),
        team=str(meta_dict.get("team", "all")),
        date=str(meta_dict.get("date", "")),
        version=str(meta_dict.get("version", "1.0")),
        status=str(meta_dict.get("status", "current")),
        source_path=str(path),
    )
    return meta, body


def _split_sections(body: str) -> list[tuple[str, str, int]]:
    """Return (heading_line, content, level) for ## and ### headings."""
    lines = body.splitlines()
    sections: list[tuple[str, str, int]] = []
    current_heading = ""
    current_level = 0
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_heading, current_lines, current_level
        if current_heading:
            sections.append((current_heading, "\n".join(current_lines).strip(), current_level))
        current_lines = []

    for line in lines:
        if line.startswith("## ") and not line.startswith("### "):
            flush()
            current_heading = line[3:].strip()
            current_level = 2
            continue
        if line.startswith("### "):
            flush()
            current_heading = line[4:].strip()
            current_level = 3
            continue
        if current_heading:
            current_lines.append(line)
    flush()
    return sections


def chunk_document(meta: DocumentMeta, body: str, *, include_subsections: bool = True) -> list[SectionChunk]:
    chunks: list[SectionChunk] = []
    is_handbook = meta.doc_id == "all-employee-handbook" or "employee_handbook" in meta.source_path
    current_chapter = ""

    for heading, content, level in _split_sections(body):
        section_title = heading
        section_id = slugify(heading)
        chunk_level = "subsection" if level == 3 else "chapter"

        if level == 3 and not (include_subsections and is_handbook):
            continue
        if level == 2 and is_handbook:
            current_chapter = section_title
            chunks.append(
                SectionChunk(
                    doc_id=meta.doc_id,
                    title=meta.title,
                    team=meta.team,
                    date=meta.date,
                    version=meta.version,
                    section_id=section_id,
                    section_title=section_title,
                    chunk_level="chapter",
                    text=content,
                    chapter_title="",
                )
            )
            if not include_subsections:
                continue
            continue
        if level == 3 and is_handbook:
            chunks.append(
                SectionChunk(
                    doc_id=meta.doc_id,
                    title=meta.title,
                    team=meta.team,
                    date=meta.date,
                    version=meta.version,
                    section_id=section_id,
                    section_title=section_title,
                    chunk_level="subsection",
                    text=content,
                    chapter_title=current_chapter,
                )
            )
            continue
        # Non-handbook: ## sections only
        if level == 2:
            chunks.append(
                SectionChunk(
                    doc_id=meta.doc_id,
                    title=meta.title,
                    team=meta.team,
                    date=meta.date,
                    version=meta.version,
                    section_id=section_id,
                    section_title=section_title,
                    chunk_level="chapter",
                    text=content,
                )
            )
    return chunks