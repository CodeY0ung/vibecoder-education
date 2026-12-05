from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_register_project():
    response = client.post("/api/projects", json={"source_url": "https://github.com/owner/repo"})
    assert response.status_code == 201
    assert response.json()["source_url"] == "https://github.com/owner/repo"


def test_reject_non_github_url():
    response = client.post("/api/projects", json={"source_url": "https://example.com/owner/repo"})
    assert response.status_code == 422
