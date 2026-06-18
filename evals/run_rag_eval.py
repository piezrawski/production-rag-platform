import json
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi.testclient import TestClient

from app.db.models import Document
from app.db.session import SessionLocal
from app.main import app

client = TestClient(app)

CASES_PATH = Path(__file__).parent / "rag_cases.json"


def clear_documents() -> None:
    db = SessionLocal()

    try:
        documents = db.query(Document).all()

        for document in documents:
            db.delete(document)

        db.commit()
    finally:
        db.close()


def upload_document(filename: str, content: str) -> UUID:
    response = client.post(
        "/documents",
        files={"file": (filename, content.encode("utf-8"), "text/plain")},
    )

    if response.status_code != 201:
        raise RuntimeError(f"Upload failed for {filename}: {response.text}")

    return UUID(response.json()["id"])


def run_case(case: dict[str, Any]) -> dict[str, Any]:
    clear_documents()

    for document in case["documents"]:
        upload_document(
            filename=document["filename"],
            content=document["content"],
        )

    response = client.post(
        "/answers",
        json={
            "question": case["question"],
            "top_k": 5,
            "max_distance": 0.8,
            "retrieval_mode": "hybrid",
        },
    )

    if response.status_code != 200:
        return {
            "name": case["name"],
            "passed": False,
            "error": response.text,
        }

    data = response.json()

    expected_document_filename = case["expected_document_filename"]
    expected_answer_terms = case["expected_answer_terms"]
    forbidden_answer_terms = case.get("forbidden_answer_terms", [])

    cited_filenames = {citation["document_filename"] for citation in data["citations"]}

    answer = data["answer"] or ""

    if expected_document_filename is None:
        passed = data["answer"] is None and data["used_chunks"] == 0
    else:
        cited_expected_document = expected_document_filename in cited_filenames
        contains_expected_terms = all(
            term.lower() in answer.lower() for term in expected_answer_terms
        )
        contains_forbidden_terms = any(
            term.lower() in answer.lower() for term in forbidden_answer_terms
        )
        passed = (
            cited_expected_document and contains_expected_terms and not contains_forbidden_terms
        )

    clear_documents()

    return {
        "name": case["name"],
        "passed": passed,
        "answer": data["answer"],
        "citations": data["citations"],
        "fallback_reason": data["fallback_reason"],
        "forbidden_answer_terms": forbidden_answer_terms,
    }


def main() -> None:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    results = [run_case(case) for case in cases]

    passed_count = sum(1 for result in results if result["passed"])
    total_count = len(results)

    print(json.dumps(results, indent=2))
    print()
    print(f"RAG eval score: {passed_count}/{total_count}")

    if passed_count != total_count:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
