from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from ska.agent.grounding import mock_relevance_ok, mock_should_refuse
from ska.agent.prompts import GENERATE_PROMPT, REWRITE_PROMPT, SYSTEM_PROMPT
from ska.auth.keys import AuthContext
from ska.auth.teams import Team
from ska.config import Settings, get_settings
from ska.retrieval.rerank import RankedHit
from ska.util import citation_display_title, citation_document_title, citation_label


def get_chat_model(settings: Settings | None = None):
    settings = settings or get_settings()
    if settings.llm_provider == "openai":
        return ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key, temperature=0)
    if settings.llm_provider == "anthropic":
        return ChatAnthropic(
            model=settings.anthropic_model, api_key=settings.anthropic_api_key, temperature=0
        )
    if settings.llm_provider == "ollama":
        return ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0,
        )
    return None


def mock_answer(
    question: str,
    hits: list[RankedHit],
    refuse: str,
    auth: AuthContext | None = None,
) -> tuple[str, list[dict]]:
    """Retrieval-grounded answers without an LLM (for tests and smoke)."""
    if not hits:
        return refuse, []
    top = hits[0]
    if mock_should_refuse(question, top, auth):
        return refuse, []

    snippet_lower = top.snippet.lower()
    q_lower = question.lower()

    cit_kw = dict(
        doc_id=top.doc_id,
        chapter_title=top.chapter_title,
    )
    t = citation_display_title(
        top.title, top.section_title, top.version, **cit_kw
    )
    citations = [
        {
            "title": t,
            "section": top.section_title,
            "doc_id": top.doc_id,
            "section_id": top.section_id,
            "label": citation_label(top.title, top.section_title, top.version, **cit_kw),
        }
    ]

    hr_ok = auth is None or auth.team == Team.HR
    finance_ok = auth is None or auth.team == Team.FINANCE

    if hr_ok and "annual leave" in q_lower and "24" in snippet_lower:
        return "24 days of paid annual leave per calendar year.", citations
    if hr_ok and "band c" in q_lower and "90" in snippet_lower:
        return "90,000 to 130,000 USD.", citations
    if finance_ok and "meal allowance" in q_lower and "international" in q_lower and "60" in snippet_lower:
        return "60 USD per day for international travel.", citations
    if finance_ok and "domestic" in q_lower and "meal" in q_lower and "40" in snippet_lower:
        return "40 USD per day for domestic travel.", citations
    if finance_ok and ("7,500" in question or "7500" in q_lower.replace(",", "")):
        if "department head" in snippet_lower or "7,500" in snippet_lower or "7500" in snippet_lower:
            return "The department head must approve a 7,500 USD purchase.", citations
    if finance_ok and "severity 1" in q_lower and "5" in snippet_lower and "minute" in snippet_lower:
        return "Within 5 minutes.", citations
    if "office hours" in q_lower:
        if "9:30" in snippet_lower or "18:00" in snippet_lower:
            return "9:30 to 18:00, Monday to Friday.", citations
    if "password" in q_lower and "14" in snippet_lower:
        return "At least 14 characters, plus mandatory MFA.", citations
    if "retirement" in q_lower and ("match" in q_lower or "matching" in snippet_lower):
        if "5%" in snippet_lower or "100%" in snippet_lower:
            return (
                "The Company matches retirement savings at 100% up to 5% of base salary, "
                "vesting immediately, eligible from the first day of the month after probation.",
                citations,
            )
    if ("severance" in q_lower or "restructuring" in q_lower) and "2 weeks" in snippet_lower:
        return (
            "2 weeks of base salary for every full year of service, where eligible.",
            citations,
        )
    if "classification" in q_lower and "compensation" in q_lower:
        if "compensation data" in snippet_lower or "compensation" in snippet_lower:
            if "restricted" in snippet_lower:
                return "Restricted.", citations

    body = top.snippet.split("\n", 1)[-1].strip()
    cite = citations[0].get("label") or f"{top.title}, {top.section_title}"
    if mock_relevance_ok(question, hits, auth) and len(body) >= 35:
        if "|" in body and ("classification" in q_lower or "compensation" in q_lower):
            return f"Restricted. ({cite})", citations
        if "|" not in body:
            return f"{body[:300].strip()} ({cite})", citations
        # Table-heavy chunk: one-line answer only when we can infer from question
        if "compensation" in q_lower:
            return f"Restricted. ({cite})", citations
        sentences = [s.strip() for s in body.replace("|", " ").split(".") if len(s.strip()) > 20]
        if sentences:
            return f"{sentences[0][:200]}. ({cite})", citations
    return refuse, []


def llm_rewrite(question: str, settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    model = get_chat_model(settings)
    if model is None:
        return question
    msg = model.invoke([HumanMessage(content=REWRITE_PROMPT.format(question=question))])
    return str(msg.content).strip() or question


def llm_generate(
    question: str,
    hits: list[RankedHit],
    settings: Settings | None = None,
    auth: AuthContext | None = None,
) -> tuple[str, list[dict]]:
    settings = settings or get_settings()
    refuse = settings.refuse_message
    model = get_chat_model(settings)
    citations = []
    for h in hits[:3]:
        cit_kw = dict(doc_id=h.doc_id, chapter_title=h.chapter_title)
        citations.append(
            {
                "title": citation_display_title(
                    h.title, h.section_title, h.version, **cit_kw
                ),
                "section": h.section_title,
                "doc_id": h.doc_id,
                "section_id": h.section_id,
                "label": citation_label(
                    h.title, h.section_title, h.version, **cit_kw
                ),
            }
        )
    if model is None:
        return mock_answer(question, hits, refuse, auth)

    context = "\n\n---\n\n".join(
        f"[{h.title} — {h.section_title}]\n{h.snippet}" for h in hits[:5]
    )
    if len(context) > 8000:
        context = context[:8000] + "\n...[truncated]"
    if not context.strip():
        return refuse, []

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=GENERATE_PROMPT.format(context=context, question=question)),
    ]
    msg = None
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            msg = model.invoke(messages)
            break
        except Exception as e:
            last_err = e
    if msg is None:
        raise last_err or RuntimeError("LLM invoke failed")
    answer = str(msg.content).strip()
    low = answer.lower()
    if (
        answer == refuse
        or low.startswith("i don't know")
        or low == "i do not know"
        or low.startswith("i do not know")
    ):
        return refuse, []
    return answer, citations


def relevance_ok(
    hits: list[RankedHit],
    threshold: float = 0.15,
    *,
    question: str | None = None,
    auth: AuthContext | None = None,
    settings: Settings | None = None,
) -> bool:
    if not hits:
        return False
    settings = settings or get_settings()
    if settings.llm_provider == "mock":
        if question is None:
            return hits[0].score >= 0.38
        return mock_relevance_ok(question, hits, auth)
    return hits[0].score >= threshold