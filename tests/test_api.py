from fastapi.testclient import TestClient
from yixue.api import app
from yixue.__main__ import main
from contextlib import redirect_stdout
from io import StringIO

client = TestClient(app)
# Fictional data only.
payload = {"date": "1990-05-15", "time": "10:30", "gender": "男", "model": "all"}

def test_health():
    assert client.get("/health").json()["service"] == "CMLRS"

def test_auth(monkeypatch):
    monkeypatch.delenv("CMLRS_API_KEY", raising=False)
    assert client.post("/v1/predict", json=payload).status_code == 503
    monkeypatch.setenv("CMLRS_API_KEY", "test-only")
    assert client.post("/v1/predict", json=payload).status_code == 401

def test_real_model(monkeypatch):
    monkeypatch.setenv("CMLRS_API_KEY", "test-only")
    headers = {"Authorization": "Bearer test-only"}
    r = client.post("/v1/predict", json=payload, headers=headers)
    assert r.status_code == 200, r.text
    out = StringIO()
    with redirect_stdout(out):
        main(["all", "1990-05-15", "10:30", "男"])
    assert r.json()["report"] == out.getvalue()
    assert "八字" in r.json()["report"] and "紫微" in r.json()["report"]
    assert client.post("/v1/predict", json={**payload,"date":"1990-02-30"},headers=headers).status_code == 422
