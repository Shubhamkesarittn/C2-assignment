#!/usr/bin/env python
"""Run Parts A–D from instructor key against ask_question and score loosely."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval_cases import CASES, REFUSE  # noqa: E402

from ska.agent.graph import ask_question
from ska.agent.llm import llm_generate
from ska.auth.keys import resolve_api_key
from ska.config import get_settings
from ska.index.ingest import get_chroma_collection, ingest_documents
from ska.retrieval.search import KnowledgeService

get_settings.cache_clear()


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower().strip())


def keyword_ok(expected: str, answer: str) -> bool:
    answer_n = norm(answer)
    if REFUSE.lower() in expected.lower():
        return answer.strip() == REFUSE
    # check primary tokens from expected
    tokens = [t for t in re.split(r"[^\w%]+", expected.lower()) if len(t) > 1]
    if not tokens:
        return expected.lower() in answer_n
    hits = sum(1 for t in tokens if t in answer_n)
    return hits >= max(1, len(tokens) // 2 + 1) or norm(expected)[:8] in answer_n


def citation_ok(citation_hint: str, citations: list, answer: str) -> bool:
    if not citation_hint:
        return True
    blob = norm(answer + " " + " ".join(str(c) for c in citations))
    parts = [p.strip() for p in re.split(r"[,/]", citation_hint) if p.strip()]
    return any(norm(p) in blob for p in parts)


def _answer(auth, question: str, service: KnowledgeService, settings, use_graph: bool) -> dict:
    if use_graph:
        return ask_question(auth, question)
    hits = service.search_knowledge(auth, question)
    if not hits:
        return {"answer": settings.refuse_message, "citations": []}
    ans, cites = llm_generate(question, hits, settings, auth)
    return {"answer": ans, "citations": cites}


def main() -> int:
    import argparse
    import os

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--graph",
        action="store_true",
        help="Use full LangGraph (slower; multiple Ollama calls per question)",
    )
    parser.add_argument("--max", type=int, default=0, help="Only run first N questions (0 = all)")
    parser.add_argument("--from-num", type=int, default=1, help="Minimum question number (inclusive)")
    parser.add_argument("--to-num", type=int, default=99, help="Maximum question number (inclusive)")
    args = parser.parse_args()

    settings = get_settings()
    use_graph = args.graph or os.environ.get("SKA_EVAL_USE_GRAPH", "").lower() in ("1", "true", "yes")
    try:
        if get_chroma_collection(settings).count() == 0:
            ingest_documents(settings)
    except Exception:
        ingest_documents(settings)

    service = KnowledgeService(settings)
    cases = [c for c in CASES if args.from_num <= c.num <= args.to_num]
    if args.max:
        cases = cases[: args.max]

    passed = failed = 0
    rows: list[str] = []
    total = len(cases)
    for i, c in enumerate(cases, start=1):
        print(f"[{i}/{total}] Q{c.num} ({settings.llm_provider})...", flush=True)
        auth = resolve_api_key(c.key, settings)
        try:
            out = _answer(auth, c.question, service, settings, use_graph)
        except Exception as exc:
            out = {"answer": f"ERROR: {exc}", "citations": []}
        ans = out.get("answer", "")
        cites = out.get("citations", [])

        if c.kind == "refuse":
            ok = ans.strip() == REFUSE
        else:
            ok = keyword_ok(c.expected, ans) and citation_ok(c.citation, cites, ans)

        if ok:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"

        cite_str = "; ".join(f"{x.get('title','')}, {x.get('section','')}" for x in cites[:2])
        rows.append(
            f"Q{c.num:02d} [{status}] key={c.key}\n"
            f"  Q: {c.question}\n"
            f"  Expected: {c.expected}\n"
            f"  Got: {ans[:200]}{'…' if len(ans)>200 else ''}\n"
            f"  Citations: {cite_str or '(none)'}\n"
        )

    report = "\n".join(rows)
    print(report, flush=True)
    print(
        f"\n=== Summary: {passed}/{len(cases)} passed, {failed} failed "
        f"(LLM_PROVIDER={settings.llm_provider}, model={getattr(settings, 'ollama_model', '')}, "
        f"graph={'yes' if use_graph else 'no'}) ===",
        flush=True,
    )
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())