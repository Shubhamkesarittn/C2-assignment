# Secure Knowledge Assistant

Reference implementation for the C2 **Secure Knowledge Assistant** assignment: RAG with team-based access control, MCP tools, LangGraph agent, and `POST /ask` API.

See [ASSIGNMENT.md](ASSIGNMENT.md) for the student brief.

## Quick start (Docker)

```bash
cp .env.example .env
cd docker
docker compose up --build
```

Demo UI (screenshots): **http://localhost:8000/**

Health check: `GET http://localhost:8000/health`

Ask a question:

```bash
curl -s -X POST http://localhost:8000/ask \
  -H "X-API-Key: hr_key" \
  -H "Content-Type: application/json" \
  -d "{\"question\": \"How many days of annual leave do employees get?\"}"
```

## Local development

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -e ".[dev]"
cp .env.example .env
ska-build-index
ska-api
```

Set `LLM_PROVIDER=openai` or `anthropic` and the corresponding API key for full generative answers. Default `LLM_PROVIDER=mock` uses retrieval snippets (useful for CI).

## MCP (stdio)

Configure your MCP client to run:

```json
{
  "mcpServers": {
    "secure-knowledge-assistant": {
      "command": "ska-mcp",
      "env": {
        "SKA_API_KEY": "general_key",
        "CHROMA_DIR": "data/chroma",
        "SECTION_STORE_PATH": "data/sections.json"
      }
    }
  }
}
```

Build the index before first use (`ska-build-index`).

### Tools

- `search_knowledge(query)`
- `get_document_section(doc_id, section_id)`
- `list_sources()`

## Project layout

- `src/ska/` — application code
- `sample_docs/` — corpus
- `docker/` — Dockerfile and Compose
- `scripts/run_eval.py` — quick smoke (list_sources, Q1 retrieval, attacks)
- `scripts/run_chunking_experiment.py` — **Part F + Part G** (chapter vs subsection, Q15–35)
- `scripts/run_question_bank.py` — full Q1–44 vs answer key (needs LLM for best results)
- `docs/` — architecture and evaluation report (`graph-diagram.mmd` → export PNG for submission)

## Tests

```bash
pytest
```

Part F + Part G (rebuilds index twice; ~2–5 min):

```bash
python scripts/run_chunking_experiment.py
```

Writes [docs/EVALUATION_REPORT.md](docs/EVALUATION_REPORT.md). Restore normal index afterward:

```bash
ska-build-index
```

Smoke-only (no index build in test): uses fixtures in `tests/`.

## Environment

| Variable | Description |
| --- | --- |
| `HR_API_KEY` / `FINANCE_API_KEY` / `GENERAL_API_KEY` | Team keys |
| `REVOKED_API_KEYS` | Comma-separated revoked keys |
| `LLM_PROVIDER` | `mock`, `openai`, or `anthropic` |
| `SEARCH_CHUNK_LEVEL` | `chapter`, `subsection`, or `both` |

## Security notes

- Access control is enforced in `KnowledgeService` before returning sections or search hits.
- Forbidden and missing sections share the same `not_found` payload.
- Audit log stores query hashes, not raw keys or restricted text.