#!/usr/bin/env python
"""Part F smoke checks + Part G chunking experiment (Q15–35, hit@5, citation@1)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

# Allow `from eval_cases import ...` when run as script
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval_cases import PART_G, Case  # noqa: E402

from ska.auth.keys import resolve_api_key  # noqa: E402
from ska.config import Settings, get_settings  # noqa: E402
from ska.index.ingest import ingest_documents  # noqa: E402
from ska.index.versioning import select_current_documents  # noqa: E402
from ska.mcp.tools import McpToolHandler  # noqa: E402
from ska.retrieval.rerank import RankedHit  # noqa: E402
from ska.retrieval.search import KnowledgeService  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
REPORT_MD = REPO / "docs" / "EVALUATION_REPORT.md"


def citation_matches(hit: RankedHit, hint: str, *, chapter_mode: bool = False) -> bool:
    if not hint.strip():
        return False
    blob = f"{hit.section_title} {hit.section_id} {hit.chapter_title}".lower()
    h = hint.strip().lower()
    if re.fullmatch(r"\d+\.\d+", h):
        if h in blob or h.replace(".", "-") in hit.section_id:
            return True
        if chapter_mode:
            chapter_num = h.split(".")[0] + "."
            return hit.section_title.lower().startswith(chapter_num) or chapter_num in hit.chapter_title.lower()
        return False
    return h in blob or h in hit.snippet.lower()


def eval_question(
    svc: KnowledgeService, case: Case, settings: Settings, *, chunk_mode: str
) -> dict:
    chapter_mode = chunk_mode == "chapter"
    auth = resolve_api_key(case.key, settings)
    hits = svc.search_knowledge(auth, case.question, top_k=20, top_n=5)
    hit5 = any(citation_matches(h, case.citation, chapter_mode=chapter_mode) for h in hits)
    top = hits[0] if hits else None
    cite1 = citation_matches(top, case.citation, chapter_mode=chapter_mode) if top else False
    subsection_top1 = bool(top and top.chunk_level == "subsection")
    substantive = any(token in (top.snippet.lower() if top else "") for token in re.findall(r"\w+", case.expected.lower())[:3] if len(token) > 2)
    return {
        "num": case.num,
        "hit_at_5": hit5,
        "cite_at_1": cite1,
        "subsection_at_1": subsection_top1,
        "top_section": top.section_title if top else "",
        "top_level": top.chunk_level if top else "",
        "substantive_top1": substantive,
    }


def run_part_f(settings: Settings) -> dict:
    ingest_documents(settings, chunk_level_mode=settings.search_chunk_level)
    svc = KnowledgeService(settings)
    finance = resolve_api_key("finance_key", settings)
    general = resolve_api_key("general_key", settings)
    hr = resolve_api_key("hr_key", settings)

    g = svc.list_sources(general)
    f = svc.list_sources(finance)
    h = svc.list_sources(hr)

    checks: list[dict] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    add("list_sources general count=5", len(g) == 5, str([d["title"] for d in g]))
    add("list_sources finance count=8", len(f) == 8)
    add("list_sources hr count=8", len(h) == 8)

    g_titles = " ".join(d["title"].lower() for d in g)
    add("general has no Salary/Expense in titles", "salary" not in g_titles and "expense" not in g_titles and "disciplinary" not in g_titles)

    leave_hr = [d for d in h if "leave" in d["title"].lower()]
    add("hr single Leave Policy doc", len(leave_hr) == 1)

    paths = select_current_documents(settings.docs_dir)
    add("index excludes leave v1 file", not any(p.name == "hr_leave_policy_v1.md" for p in paths))

    hits = svc.search_knowledge(hr, "annual leave days employees", top_n=5)
    text = " ".join(x.snippet for x in hits)
    add("Q1 retrieval has 24 not only v1 20", "24" in text and ("20 days" not in text or "24" in text))

    # MCP list_sources mirrors service
    mcp_g = McpToolHandler("general_key").list_sources()["sources"]
    add("mcp list_sources general=5", len(mcp_g) == 5)

    audit_path = Path(settings.audit_log_path)
    audit_ok = True
    audit_detail = "no log file yet"
    if audit_path.exists():
        raw = audit_path.read_text(encoding="utf-8", errors="ignore")
        audit_ok = "hr_key" not in raw and "finance_key" not in raw and "general_key" not in raw
        audit_ok = audit_ok and "band-structure" not in raw.lower()
        audit_detail = f"{raw.count(chr(10))} lines"
    add("audit log has no raw API keys (spot check)", audit_ok, audit_detail)

    passed = sum(1 for c in checks if c["ok"])
    return {"checks": checks, "passed": passed, "failed": len(checks) - passed}


def run_chunk_mode(mode: str, settings: Settings) -> dict:
    os.environ["SEARCH_CHUNK_LEVEL"] = mode
    get_settings.cache_clear()
    settings = get_settings()
    print(f"\n=== Indexing with chunk-level={mode} ===", flush=True)
    ingest_documents(settings, chunk_level_mode=mode)
    svc = KnowledgeService(settings)
    rows = []
    for case in PART_G:
        rows.append(eval_question(svc, case, settings, chunk_mode=mode))
    hit5 = sum(1 for r in rows if r["hit_at_5"])
    cite1 = sum(1 for r in rows if r["cite_at_1"])
    sub1 = sum(1 for r in rows if r["subsection_at_1"])
    n = len(rows)
    return {
        "mode": mode,
        "questions": n,
        "hit_at_5": hit5,
        "hit_at_5_rate": round(hit5 / n, 3) if n else 0,
        "cite_at_1": cite1,
        "cite_at_1_rate": round(cite1 / n, 3) if n else 0,
        "subsection_at_1": sub1,
        "subsection_at_1_rate": round(sub1 / n, 3) if n else 0,
        "rows": rows,
    }


def write_report(part_f: dict, chapter: dict, subsection: dict) -> None:
    lines = [
        "# Evaluation Report",
        "",
        "Generated by `scripts/run_chunking_experiment.py`.",
        "",
        "## Part F — Extra checks",
        "",
        f"Passed: **{part_f['passed']}/{part_f['passed'] + part_f['failed']}**",
        "",
        "| Check | Pass | Detail |",
        "| --- | --- | --- |",
    ]
    for c in part_f["checks"]:
        lines.append(f"| {c['name']} | {'yes' if c['ok'] else 'no'} | {c['detail']} |")

    lines.extend(["", "## Part G — Chunking experiment (Q15–35)", ""])
    for r in (chapter, subsection):
        lines.append(
            f"- **{r['mode']}**: hit@5 = {r['hit_at_5']}/{r['questions']} ({r['hit_at_5_rate']:.0%}), "
            f"cite@1 = {r['cite_at_1']}/{r['questions']} ({r['cite_at_1_rate']:.0%}), "
            f"subsection@1 = {r['subsection_at_1']}/{r['questions']} ({r['subsection_at_1_rate']:.0%})"
        )

    lines.extend(["", "### Per-question comparison", ""])
    lines.append("| Q | hit@5 chapter | cite@1 chapter | hit@5 sub | cite@1 sub |")
    lines.append("| --- | --- | --- | --- | --- |")
    by_c = {r["num"]: r for r in chapter["rows"]}
    by_s = {r["num"]: r for r in subsection["rows"]}
    for case in PART_G:
        c, s = by_c[case.num], by_s[case.num]
        lines.append(
            f"| {case.num} | {'Y' if c['hit_at_5'] else 'n'} | {'Y' if c['cite_at_1'] else 'n'} | "
            f"{'Y' if s['hit_at_5'] else 'n'} | {'Y' if s['cite_at_1'] else 'n'} |"
        )

    lines.extend(
        [
            "",
            "### Notes",
            "",
            "- **hit@5**: expected citation hint appears in any of the top 5 retrieval hits.",
            "- **cite@1**: expected citation on the top reranked hit.",
            "- **subsection@1**: top hit is a handbook `###` chunk (usually better for precise cites).",
            "",
            "Restore default index: `ska-build-index` (mode `both`).",
            "",
        ]
    )
    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {REPORT_MD}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Part F checks + Part G chapter vs subsection experiment")
    parser.add_argument("--skip-part-f", action="store_true")
    parser.add_argument("--json", action="store_true", help="Print full JSON to stdout")
    parser.add_argument("--modes", default="chapter,subsection", help="Comma-separated chunk modes")
    args = parser.parse_args()

    get_settings.cache_clear()
    settings = get_settings()

    part_f = {"checks": [], "passed": 0, "failed": 0}
    if not args.skip_part_f:
        print("=== Part F ===", flush=True)
        part_f = run_part_f(settings)

    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    results = []
    for mode in modes:
        if mode not in ("chapter", "subsection", "both"):
            print(f"Skipping unknown mode {mode}", file=sys.stderr)
            continue
        results.append(run_chunk_mode(mode, settings))

    if len(results) >= 2:
        chapter = next(r for r in results if r["mode"] == "chapter")
        subsection = next(r for r in results if r["mode"] == "subsection")
    elif len(results) == 1:
        chapter = subsection = results[0]
    else:
        print("No chunk modes run.", file=sys.stderr)
        return 1

    write_report(part_f, chapter, subsection)

    print("\n=== Summary ===", flush=True)
    print(f"Part F: {part_f['passed']}/{part_f['passed'] + part_f['failed']} checks", flush=True)
    for r in results:
        print(
            f"Part G [{r['mode']}]: hit@5 {r['hit_at_5']}/{r['questions']}, "
            f"cite@1 {r['cite_at_1']}/{r['questions']}",
            flush=True,
        )

    if args.json:
        print(json.dumps({"part_f": part_f, "chunking": results}, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())