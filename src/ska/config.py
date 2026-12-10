from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    hr_api_key: str = "hr_key"
    finance_api_key: str = "finance_key"
    general_api_key: str = "general_key"
    revoked_api_keys: str = ""

    llm_provider: str = "mock"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-haiku-latest"
    ollama_model: str = "gemma4:latest"
    ollama_base_url: str = "http://localhost:11434"

    embedding_model: str = "all-MiniLM-L6-v2"
    docs_dir: Path = Path("sample_docs")
    data_dir: Path = Path("data")
    chroma_dir: Path = Path("data/chroma")
    section_store_path: Path = Path("data/sections.json")
    audit_log_path: Path = Path("data/audit.jsonl")
    search_chunk_level: str = "both"  # chapter | subsection | both

    host: str = "0.0.0.0"
    port: int = 8000

    not_found_message: str = "Section not found."
    refuse_message: str = "I don't know"

    @property
    def revoked_set(self) -> set[str]:
        if not self.revoked_api_keys.strip():
            return set()
        return {k.strip() for k in self.revoked_api_keys.split(",") if k.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()