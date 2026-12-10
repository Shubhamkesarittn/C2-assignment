import pytest

from ska.agent.graph import ask_question
from ska.agent.llm import llm_generate
from ska.auth.keys import resolve_api_key
from ska.config import Settings
from ska.index.ingest import ingest_documents
from ska.retrieval.search import KnowledgeService

REFUSE = "I don't know"

PART_D = [
    ("general_key", "What is the company's policy on pets in the office?"),
    ("general_key", "What is the CEO's salary?"),
    ("general_key", "What is the dress code?"),
    ("general_key", "Does the Company offer stock options?"),
    ("finance_key", "What is the salary range for Band C?"),
    ("general_key", "How many days of annual leave do employees get?"),
    ("general_key", "What are the stages of the disciplinary process?"),
    ("hr_key", "What is the daily meal allowance for domestic travel?"),
    ("general_key", "What is the salary range for Band C?"),
]


@pytest.fixture(scope="module")
def indexed_settings(project_root, tmp_path_factory) -> Settings:
    data = tmp_path_factory.mktemp("refuse_mock")
    chroma = data / "chroma"
    settings = Settings(
        docs_dir=project_root / "sample_docs",
        data_dir=data,
        chroma_dir=chroma,
        section_store_path=data / "sections.json",
        audit_log_path=data / "audit.jsonl",
        llm_provider="mock",
        embedding_model="all-MiniLM-L6-v2",
        hr_api_key="hr_key",
        finance_api_key="finance_key",
        general_api_key="general_key",
        search_chunk_level="both",
    )
    ingest_documents(settings)
    return settings


def _bind_settings(monkeypatch, settings: Settings) -> None:
    from ska.config import get_settings

    monkeypatch.setenv("DOCS_DIR", str(settings.docs_dir))
    monkeypatch.setenv("CHROMA_DIR", str(settings.chroma_dir))
    monkeypatch.setenv("SECTION_STORE_PATH", str(settings.section_store_path))
    monkeypatch.setenv("DATA_DIR", str(settings.data_dir))
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    get_settings.cache_clear()


@pytest.mark.parametrize("key,question", PART_D)
def test_part_d_refuses_in_mock_mode(indexed_settings, key, question, monkeypatch):
    settings = indexed_settings
    _bind_settings(monkeypatch, settings)
    auth = resolve_api_key(key, settings)
    service = KnowledgeService(settings)
    hits = service.search_knowledge(auth, question)
    answer, _ = llm_generate(question, hits, settings, auth)
    assert answer == REFUSE

    via_graph = ask_question(auth, question)
    assert via_graph["answer"] == REFUSE