# Project Scope

## Goal

Build a production-style RAG backend that demonstrates practical backend engineering and applied AI system design.

The goal is not to build a toy chatbot. The goal is to show an end-to-end backend system with ingestion, retrieval, generation, citations, evaluation, testing, observability, and CI.

## In scope

- FastAPI API
- PostgreSQL + pgvector
- Alembic migrations
- SQLAlchemy models
- `.txt` ingestion
- text-based `.pdf` ingestion
- chunking with overlap
- embedding provider interface
- deterministic test embeddings
- OpenAI-compatible embeddings
- vector retrieval
- hybrid retrieval
- structured answer generation
- backend-controlled citations
- insufficient-context fallback
- prompt injection eval cases
- basic structured logging
- request ID middleware
- GitHub Actions CI
- demo seed data

## Out of scope for MVP

- user authentication
- multi-tenant workspaces
- collection / knowledge base isolation
- advanced PDF OCR
- agentic workflows
- LangChain / LangGraph
- reranking
- Kubernetes
- frontend UI
- billing

## Future improvements

### Collection isolation

Add `collection_id` or `knowledge_base_id` to documents and retrieval requests.

This prevents cross-contamination between datasets and is required for multi-user or multi-tenant scenarios.

### Separate test and eval databases

Use separate databases for:

- local development
- automated tests
- RAG evaluations

This prevents eval data and manual development data from affecting tests.

### Reranking

Add a reranking stage after initial hybrid retrieval to improve final context quality.

### Token usage and cost logging

Track:

- input tokens
- output tokens
- total tokens
- estimated cost
- provider latency

### OpenTelemetry tracing

Add traces for:

- request handling
- query embedding
- vector search
- keyword search
- hybrid merge
- LLM generation
- citation mapping

### Deployment

Deploy the API to a cloud platform with managed PostgreSQL and environment-based provider configuration.
