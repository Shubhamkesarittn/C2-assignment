FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
COPY sample_docs ./sample_docs
COPY scripts ./scripts
COPY config ./config

RUN pip install --no-cache-dir -e .

ENV DOCS_DIR=sample_docs
ENV DATA_DIR=/data
ENV CHROMA_DIR=/data/chroma
ENV SECTION_STORE_PATH=/data/sections.json
ENV AUDIT_LOG_PATH=/data/audit.jsonl
ENV LLM_PROVIDER=mock

EXPOSE 8000

CMD ["sh", "-c", "ska-build-index && ska-api"]