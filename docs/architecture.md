# Architecture

## System overview

```mermaid
flowchart TB
  subgraph clients [Clients]
    MCPClient[MCP client]
    HTTPClient[POST /ask]
  end
  subgraph edge [API layer]
    Auth[API key to team]
    MCP[MCP stdio server]
    API[FastAPI]
  end
  subgraph agentLayer [LangGraph agent]
    Retrieve[retrieve]
    Rewrite[rewrite once]
    Generate[generate answer]
    Refuse[refuse]
  end
  subgraph core [Knowledge core]
    KS[KnowledgeService]
    ACL[team filter]
    Rerank[rerank]
  end
  subgraph storage [Storage]
    Chroma[(Chroma vectors)]
    Sections[(sections.json)]
    Audit[(audit.jsonl)]
  end
  MCPClient --> MCP
  HTTPClient --> API
  MCP --> Auth
  API --> Auth
  Auth --> agentLayer
  agentLayer --> KS
  MCP --> KS
  KS --> ACL
  ACL --> Chroma
  KS --> Sections
  Auth --> Audit
  KS --> Audit
```

## Ingestion

1. Select one file per `doc_id` (prefer `status: current`).
2. Chunk on `##` sections; handbook also stores `###` subsections.
3. Embed with sentence-transformers; persist to Chroma + `sections.json`.

## Access control

| Key | Teams allowed |
| --- | --- |
| `hr_key` | `hr`, `all` |
| `finance_key` | `finance`, `all` |
| `general_key` | `all` |

Forbidden sections use the same `not_found` response as unknown IDs.

LangGraph deliverable: edit `graph-diagram.mmd` and export to `graph-diagram.png` (e.g. Mermaid Live Editor).

## LangGraph flow

```mermaid
stateDiagram-v2
  [*] --> retrieve
  retrieve --> generate: relevant hits
  retrieve --> rewrite: weak hits and no rewrite yet
  retrieve --> refuse: weak hits after rewrite
  rewrite --> retrieve
  generate --> [*]
  refuse --> [*]
```