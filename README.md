# Production RAG Platform

Production-style Retrieval-Augmented Generation backend built with FastAPI, PostgreSQL, pgvector, SQLAlchemy, Alembic, OpenAI-compatible providers, structured answer generation, citations, evaluation cases, and CI.

The project demonstrates a complete RAG pipeline:

```text
document upload
-> text extraction
-> chunking
-> embeddings
-> pgvector storage
-> vector / hybrid retrieval
-> structured LLM answer generation
-> citation-safe API response
```

## Features

- FastAPI backend with typed request and response schemas
- PostgreSQL 16 with pgvector
- SQLAlchemy ORM and Alembic migrations
- `.txt` and text-based `.pdf` document ingestion
- Text chunking with overlap
- Provider-based embeddings:
  - deterministic hash provider for local tests
  - OpenAI-compatible provider for semantic retrieval
- Vector search with cosine distance
- Hybrid retrieval using vector search + PostgreSQL full-text search + RRF
- Structured answer generation
- Citation mapping controlled by the backend
- Fallback behavior when context is insufficient
- Prompt injection evaluation cases
- Basic RAG observability with request IDs and structured logs
- Demo seed data
- GitHub Actions CI

## Tech stack

- Python 3.12
- FastAPI
- SQLAlchemy
- Alembic
- PostgreSQL
- pgvector
- Pydantic
- OpenAI Python SDK
- pypdf
- pytest
- Ruff
- Docker Compose
- uv

## Quick start

### 1. Clone the repo

```bash
git clone https://github.com/piezrawski/production-rag-platform.git
cd production-rag-platform
```

### 2. Create environment file

```bash
cp .env.example .env
```

For local deterministic testing, keep:

```env
EMBEDDING_PROVIDER=hash
GENERATION_PROVIDER=fake
```

For real semantic RAG, set:

```env
EMBEDDING_PROVIDER=openai
GENERATION_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_GENERATION_MODEL=gpt-4.1-mini
```

### 3. Start database

```bash
make db-up
```

### 4. Run migrations

```bash
make migrate
```

### 5. Seed demo documents

```bash
make seed-demo
```

### 6. Run API

```bash
make run
```

API will be available at:

```text
http://127.0.0.1:8000
```

Swagger docs:

```text
http://127.0.0.1:8000/docs
```

## Example: ask a grounded question

```bash
curl -X POST "http://127.0.0.1:8000/answers" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the refund period?",
    "top_k": 3,
    "max_distance": 0.8,
    "retrieval_mode": "hybrid"
  }'
```

Example response:

```json
{
  "answer": "Customers can return unused products within 30 days.",
  "citations": [
    {
      "source_number": 1,
      "document_id": "8b7f...",
      "document_filename": "refund_policy.txt",
      "chunk_id": "2d3a...",
      "chunk_index": 0,
      "distance": 0.42,
      "similarity": 0.58
    }
  ],
  "retrieved_chunks": 3,
  "used_chunks": 1,
  "fallback_reason": null,
  "confidence": 0.91,
  "reasoning_summary": "The retrieved context states the return period directly."
}
```

## Development commands

```bash
make run            # Run FastAPI locally
make test           # Run migrations and tests
make lint           # Run Ruff linting
make format         # Format and auto-fix lint issues
make format-check   # Check formatting for CI
make migrate        # Run Alembic migrations
make eval           # Run local RAG eval cases
make seed-demo      # Seed demo documents
make db-up          # Start PostgreSQL + pgvector
make db-down        # Stop Docker services
```

## Testing strategy

The project uses deterministic providers for automated tests:

```env
EMBEDDING_PROVIDER=hash
GENERATION_PROVIDER=fake
```

This keeps CI fast, repeatable, and independent of external APIs.

Real semantic behavior can be tested locally with:

```env
EMBEDDING_PROVIDER=openai
GENERATION_PROVIDER=openai
```

## RAG evaluation

The project includes a small evaluation harness in `evals/`.

It tests:

- expected answer terms
- expected cited document
- insufficient context fallback
- prompt injection resistance

Run:

```bash
make eval
```

## Observability

Every HTTP request gets an `X-Request-ID` header.

The `/answers` endpoint emits structured logs with:

- request ID
- retrieval mode
- top_k
- max_distance
- retrieved chunks
- used chunks
- embedding provider
- generation provider
- confidence
- fallback reason
- citation distance range
- request duration

This helps debug retrieval quality, answer fallback behavior, and provider configuration.

## Project status

This is a production-grade RAG backend MVP.

Implemented:

- document ingestion
- text extraction
- chunking
- embeddings
- pgvector storage
- vector search
- hybrid retrieval
- structured answer generation
- backend-controlled citations
- eval harness
- prompt injection cases
- observability basics
- CI
- demo seed data

Planned improvements (if I decide to explore this project further):

- collection / knowledge base isolation
- separate test and eval databases
- reranking
- token usage and cost logging
- OpenTelemetry tracing
- deployment
- richer PDF parsing and OCR support
