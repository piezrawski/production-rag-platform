# Architecture

## High-level flow

```mermaid
flowchart TD
    A[Client] --> B[FastAPI API]

    B --> C[Document Upload Endpoint]
    C --> D[Text Extraction]
    D --> E[Chunking Service]
    E --> F[Embedding Provider]
    F --> G[(PostgreSQL + pgvector)]

    A --> H[Search / Answer Endpoint]
    H --> I[Embedding Provider]
    I --> J[Vector Retrieval]
    H --> K[Keyword Retrieval]
    J --> L[Hybrid Merge / RRF]
    K --> L
    L --> M[Generation Provider]
    M --> N[Structured Answer]
    N --> O[Backend Citation Mapping]
    O --> A
```

## Main components

### API layer

FastAPI exposes endpoints for:

- health checks
- document upload
- document listing and debug inspection
- search
- grounded answers

### Ingestion pipeline

Uploaded files go through:

```text
file validation
-> text extraction
-> chunking
-> embedding
-> database persistence
```

Supported formats:

- `.txt`
- text-based `.pdf`

Scanned PDFs are not supported yet because OCR is intentionally out of scope for the MVP.

### Embedding providers

The embedding layer uses a provider interface.

Current providers:

- `hash` - deterministic local provider for tests
- `openai` - OpenAI-compatible semantic embedding provider

The hash provider is not semantically meaningful. It exists so tests can run without external APIs.

### Retrieval

The platform supports two retrieval modes.

#### Vector retrieval

```text
query -> embedding -> cosine distance search in pgvector
```

#### Hybrid retrieval

```text
vector search + PostgreSQL full-text search -> Reciprocal Rank Fusion
```

Hybrid retrieval improves matching for exact terms, names, keywords, and phrases that may not be ranked strongly by vector search alone.

### Generation

The answer generation layer also uses a provider interface.

Current providers:

- `fake` - deterministic test provider
- `openai` - OpenAI-compatible structured generation provider

The OpenAI provider returns structured output. The backend does not trust the model to invent document IDs or chunk IDs. Instead, the model returns source numbers, and the backend maps those source numbers to retrieved chunks.

### Citation safety

The LLM can return:

```json
{
  "used_source_numbers": [1]
}
```

The backend maps:

```text
source 1 -> retrieved_chunks[0]
```

This prevents hallucinated citation IDs.

### Fallback behavior

The API returns fallback responses when:

- no sufficiently relevant context is found
- the model marks the context as insufficient
- the model returns an empty answer
- the model does not cite a valid retrieved source

### Observability

The app includes basic observability:

- request ID middleware
- `X-Request-ID` response header
- structured JSON logs
- RAG-specific diagnostics for answer generation

This helps debug retrieval quality and answer behavior.
