from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_response_includes_request_id_header() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    assert response.headers["X-Request-ID"]


def test_response_preserves_incoming_request_id_header() -> None:
    response = client.get(
        "/health",
        headers={"X-Request-ID": "test-request-id"},
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "test-request-id"
