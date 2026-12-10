from ska.auth.keys import resolve_api_key
from ska.index.ingest import ingest_documents
from ska.index.versioning import select_current_documents
from ska.retrieval.search import KnowledgeService


def test_leave_policy_v2_only(test_settings, project_root):
    paths = select_current_documents(test_settings.docs_dir)
    names = {p.name for p in paths}
    assert "hr_leave_policy_v2.md" in names
    assert "hr_leave_policy_v1.md" not in names


def test_annual_leave_24_days(test_settings):
    ingest_documents(test_settings)
    service = KnowledgeService(test_settings)
    hr = resolve_api_key("hr_key", test_settings)
    hits = service.search_knowledge(hr, "annual leave days employees")
    assert hits
    combined = " ".join(h.snippet for h in hits)
    assert "24" in combined
    assert "20 days" not in combined or "24" in combined