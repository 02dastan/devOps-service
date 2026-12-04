from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root():
    r = client.get("/")
    assert r.status_code == 200 and r.json()["message"]


def test_root_default_greeting():
    assert client.get("/").json()["message"] == "Hello, DevOps"


def test_healthz():
    assert client.get("/healthz").json() == {"status": "ok"}


def test_notes():
    assert len(client.get("/notes").json()) == 2

def test_time():
    assert "utc" in client.get("/time").json()

def test_metrics_count_requests_by_route():
    client.get("/healthz")
    client.get("/no-such-page-42")
    text = client.get("/metrics").text
    assert 'http_requests_total{code="200",method="GET",route="/healthz"}' in text
    assert 'route="unmatched"' in text
    assert "/no-such-page-42" not in text
    assert "http_request_duration_seconds_bucket" in text
