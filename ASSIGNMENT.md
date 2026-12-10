# Problem Statement: Secure Knowledge Assistant

**Format:** Individual project  
**Submit date:** 10 Dec 2026

## Background

A company keeps about 40 documents (policies, handbooks, runbooks, finance guidelines) in different places. Employees waste time searching, and some documents are confidential: HR files are for HR only, finance files are for finance only.

## Problem

Build an assistant that answers employee questions from these documents. It must:

1. Cite the document and section behind every answer.
2. Show a user only the content their team is allowed to see.
3. Say **"I don't know"** when the documents do not contain the answer (including when content exists but the caller is not allowed to see it).
4. Work both as a Claude tool (MCP) and as an API for company apps.

## What to Build

1. **Retrieval pipeline:** split documents by section, keep team, date and version metadata, create embeddings, and rerank results.
2. **MCP server** with three tools: `search_knowledge`, `get_document_section`, and `list_sources`. The user's team comes from their API key, never from the question.
3. **LangGraph agent** that routes the question, checks the retrieved content, rewrites the query once if needed, answers with citations, and refuses when nothing relevant is found.
4. **API endpoint** `POST /ask` with API key authentication, packaged with Docker.
5. **Evaluation report** with retrieval accuracy and answer accuracy.

## Rules

- **Server-side access control:** permissions are enforced by server code, never by a prompt.
- **Generic "not found":** a restricted document gets the same reply as a missing one.
- **Log every call:** record time, team, tool, query and outcome — never raw API keys or restricted content.

## Sample corpus

This repository includes `sample_docs/` (12 Markdown files) with YAML front matter:

- `title`, `doc_id`, `team` (`hr` | `finance` | `all`), `date`, `version`, and optional `status`.
- Sections use `##` headings; the Employee Handbook also uses numbered `###` subsections.

Test API keys (for local development only):

| Key | Team | Visible documents |
| --- | --- | --- |
| `hr_key` | HR | `hr` + `all` |
| `finance_key` | Finance | `finance` + `all` |
| `general_key` | General | `all` only |

## API contract

```http
POST /ask
X-API-Key: <key>
Content-Type: application/json

{"question": "How many days of annual leave do employees get?"}
```

Response:

```json
{
  "answer": "...",
  "citations": [{"title": "...", "section": "...", "doc_id": "...", "section_id": "..."}]
}
```

Refusal response must use exactly: **I don't know**

Missing, invalid, or revoked keys return **401**.

## Citation format

Use `Document Title, Section Title`. For handbook subsections, include the numbered subsection title when applicable.

## Deliverables

1. Code repository with README and LangGraph diagram
2. Public repository
3. Docker setup (`docker compose up` from `docker/`)
4. 4–5 minute screen recording demonstrating MCP or API, access control, and citations

## Submission checklist

- [ ] No secrets in git (use `.env` from `.env.example`)
- [ ] `docker compose up` builds index and serves `POST /ask`
- [ ] MCP tools work with `SKA_API_KEY` in the environment
- [ ] Evaluation report in `docs/EVALUATION_REPORT.md`
- [ ] Video link in README