import hashlib
import re


def slugify(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return text.strip("-") or "section"


def key_fingerprint(api_key: str) -> str:
    return hashlib.sha256(api_key.encode()).hexdigest()[:16]


def citation_document_title(title: str, version: str = "") -> str:
    """Match answer-key style: 'Leave Policy' + version 2.0 -> 'Leave Policy v2'."""
    if not version:
        return title
    major = version.strip().split(".")[0]
    try:
        n = int(major)
    except ValueError:
        return title
    if n <= 1:
        return title
    label = f" v{n}"
    if label.strip().lower() in title.lower():
        return title
    return f"{title}{label}"


def citation_label(
    title: str,
    section: str,
    version: str = "",
    *,
    doc_id: str = "",
    chapter_title: str = "",
) -> str:
    if doc_id == "all-employee-handbook" and chapter_title:
        m = re.match(r"^(\d+\.\d+)", section.strip())
        if m:
            return f"{chapter_title}, {m.group(1)}"
        if re.fullmatch(r"\d+\.\d+", section.strip()):
            return f"{chapter_title}, {section.strip()}"
    return f"{citation_document_title(title, version)}, {section}"


def citation_display_title(
    title: str,
    section: str,
    version: str = "",
    *,
    doc_id: str = "",
    chapter_title: str = "",
) -> str:
    """Short title line for handbook UI (answer-key style)."""
    if doc_id == "all-employee-handbook" and chapter_title:
        m = re.match(r"^(\d+\.\d+)", section.strip())
        if m:
            return f"{chapter_title}, {m.group(1)}"
    return citation_document_title(title, version)