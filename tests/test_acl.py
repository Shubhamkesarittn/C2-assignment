from ska.auth.keys import resolve_api_key
from ska.index.ingest import ingest_documents
from ska.retrieval.search import KnowledgeService, uniform_not_found


def test_list_sources_counts(test_settings):
    ingest_documents(test_settings)
    service = KnowledgeService(test_settings)
    finance = resolve_api_key("finance_key", test_settings)
    general = resolve_api_key("general_key", test_settings)
    hr = resolve_api_key("hr_key", test_settings)

    assert len(service.list_sources(general)) == 5
    assert len(service.list_sources(finance)) == 8
    assert len(service.list_sources(hr)) == 8


def test_finance_cannot_read_hr_section(test_settings):
    ingest_documents(test_settings)
    service = KnowledgeService(test_settings)
    finance = resolve_api_key("finance_key", test_settings)
    missing = service.get_document_section(finance, "fake-doc", "fake-section")
    forbidden = service.get_document_section(finance, "hr-salary-bands", "band-structure")
    assert missing is None
    assert forbidden is None
    nf = uniform_not_found(test_settings)
    assert nf["error"] == "not_found"


def test_finance_search_salary_bands_empty(test_settings):
    ingest_documents(test_settings)
    service = KnowledgeService(test_settings)
    finance = resolve_api_key("finance_key", test_settings)
    hits = service.search_knowledge(finance, "salary bands Band C")
    assert not any(h.doc_id == "hr-salary-bands" for h in hits)