import shutil
from pathlib import Path

import pytest

from ska.config import Settings


@pytest.fixture(scope="session")
def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture
def test_settings(project_root: Path, tmp_path: Path) -> Settings:
    data = tmp_path / "data"
    chroma = data / "chroma"
    docs = project_root / "sample_docs"
    settings = Settings(
        docs_dir=docs,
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
    if chroma.exists():
        shutil.rmtree(chroma)
    return settings