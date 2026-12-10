from typing import TypedDict

from langgraph.graph import END, StateGraph

from ska.agent.llm import llm_generate, llm_rewrite, relevance_ok
from ska.auth.keys import AuthContext
from ska.config import get_settings
from ska.retrieval.rerank import RankedHit
from ska.retrieval.search import KnowledgeService


class AgentState(TypedDict, total=False):
    question: str
    query: str
    hits: list[RankedHit]
    rewrite_used: bool
    answer: str
    citations: list[dict]


def build_agent_graph(auth: AuthContext, service: KnowledgeService | None = None):
    service = service or KnowledgeService()
    settings = get_settings()

    def retrieve(state: AgentState) -> AgentState:
        query = state.get("query") or state["question"]
        hits = service.search_knowledge(auth, query)
        return {**state, "query": query, "hits": hits}

    def check_relevance(state: AgentState) -> str:
        hits = state.get("hits") or []
        if relevance_ok(hits, question=state["question"], auth=auth, settings=settings):
            return "generate"
        if not state.get("rewrite_used"):
            return "rewrite"
        return "refuse"

    def rewrite(state: AgentState) -> AgentState:
        new_q = llm_rewrite(state["question"])
        return {**state, "query": new_q, "rewrite_used": True}

    def generate(state: AgentState) -> AgentState:
        hits = state.get("hits") or []
        answer, citations = llm_generate(state["question"], hits, settings, auth)
        if answer == settings.refuse_message:
            return {**state, "answer": settings.refuse_message, "citations": []}
        return {**state, "answer": answer, "citations": citations}

    def refuse(state: AgentState) -> AgentState:
        return {**state, "answer": settings.refuse_message, "citations": []}

    graph = StateGraph(AgentState)
    graph.add_node("retrieve", retrieve)
    graph.add_node("rewrite", rewrite)
    graph.add_node("generate", generate)
    graph.add_node("refuse", refuse)
    graph.set_entry_point("retrieve")
    graph.add_conditional_edges("retrieve", check_relevance, {"generate": "generate", "rewrite": "rewrite", "refuse": "refuse"})
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("generate", END)
    graph.add_edge("refuse", END)
    return graph.compile()


def ask_question(auth: AuthContext, question: str) -> dict:
    graph = build_agent_graph(auth)
    result = graph.invoke({"question": question, "rewrite_used": False})
    return {
        "answer": result.get("answer", get_settings().refuse_message),
        "citations": result.get("citations", []),
    }