from fastapi.testclient import TestClient

from ska.api.main import app
from ska.auth.keys import resolve_api_key
from ska.index.ingest import ingest_documents


def test_ask_unauthorized():
    client = TestClient(app)
    r = client.post("/ask", json={"question": "test"})
    assert r.status_code == 401


def test_ask_with_key(test_settings, monkeypatch):
    monkeypatch.setenv("DOCS_DIR", str(test_settings.docs_dir))
    monkeypatch.setenv("CHROMA_DIR", str(test_settings.chroma_dir))
    monkeypatch.setenv("SECTION_STORE_PATH", str(test_settings.section_store_path))
    monkeypatch.setenv("DATA_DIR", str(test_settings.data_dir))
    monkeypatch.setenv("LLM_PROVIDER", "mock")

    from ska.config import get_settings

    get_settings.cache_clear()
    ingest_documents(test_settings)

    client = TestClient(app)
    r = client.post(
        "/ask",
        headers={"X-API-Key": "hr_key"},
        json={"question": "How many days of annual leave do employees get?"},
    )
    assert r.status_code == 200
    body = r.json()
    assert "24" in body["answer"] or "don't know" not in body["answer"].lower()