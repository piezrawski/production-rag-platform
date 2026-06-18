# API Examples

## Health check

```bash
curl -i "http://127.0.0.1:8000/health"
```

## Upload text document

```bash
curl -X POST "http://127.0.0.1:8000/documents" \
  -F "file=@refund_policy.txt;type=text/plain"
```

## Upload PDF document

```bash
curl -X POST "http://127.0.0.1:8000/documents" \
  -F "file=@refund_policy.pdf;type=application/pdf"
```

## List documents

```bash
curl "http://127.0.0.1:8000/documents"
```

## Get document detail

```bash
curl "http://127.0.0.1:8000/documents/<DOCUMENT_ID>"
```

## List document chunks

```bash
curl "http://127.0.0.1:8000/documents/<DOCUMENT_ID>/chunks"
```

## Vector search

```bash
curl -X POST "http://127.0.0.1:8000/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the refund period?",
    "top_k": 3,
    "max_distance": 0.8,
    "retrieval_mode": "vector"
  }'
```

## Hybrid search

```bash
curl -X POST "http://127.0.0.1:8000/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the refund period?",
    "top_k": 3,
    "max_distance": 0.8,
    "retrieval_mode": "hybrid"
  }'
```

## Grounded answer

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

## Grounded answer with request ID

```bash
curl -X POST "http://127.0.0.1:8000/answers" \
  -H "Content-Type: application/json" \
  -H "X-Request-ID: local-debug-001" \
  -d '{
    "question": "How long does standard shipping take?",
    "top_k": 3,
    "max_distance": 0.8,
    "retrieval_mode": "hybrid"
  }'
```
