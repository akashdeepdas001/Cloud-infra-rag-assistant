import hashlib

import pytest
from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import FakeListChatModel

from backend.main import app, get_engine
from backend.rag_engine import NOT_FOUND, InfraRAGEngine
from backend.redact import redact

H = {"X-API-Key": "k"}


class WordEmbeddings(Embeddings):
    """Offline stand-in: texts sharing words are close."""

    def embed_query(self, text):
        v = [0.0] * 256
        for word in text.lower().split():
            v[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1
        return v if any(v) else [1.0] * 256

    def embed_documents(self, texts):
        return [self.embed_query(t) for t in texts]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("API_KEY", "k")
    engine = InfraRAGEngine(WordEmbeddings(), FakeListChatModel(responses=["answer"] * 5),
                            str(tmp_path), max_distance=0.8)
    app.dependency_overrides[get_engine] = lambda: engine
    yield TestClient(app)
    app.dependency_overrides.clear()


def upload(c, text, name="disk.txt"):
    return c.post("/upload", files={"file": (name, text.encode())}, headers=H)


def test_auth(client):
    assert client.get("/documents").status_code == 401


def test_upload_ask_replace_delete(client):
    assert upload(client, "disk full check df usage").json()["chunks_indexed"] == 1
    upload(client, "disk full check df usage")
    assert client.get("/documents", headers=H).json() == {"disk.txt": 1}
    r = client.post("/ask", json={"question": "disk full check df"}, headers=H).json()
    assert r["answer"] == "answer" and r["sources"][0]["source"] == "disk.txt"
    r = client.post("/ask", json={"question": "zebra giraffe elephant"}, headers=H).json()
    assert r == {"answer": NOT_FOUND, "sources": []}
    assert client.delete("/documents/disk.txt", headers=H).status_code == 200
    assert client.get("/documents", headers=H).json() == {}


def test_bad_uploads(client):
    assert upload(client, "x", "run.exe").status_code == 400
    assert upload(client, "   ", "empty.txt").status_code == 422


def test_log_analysis(client):
    r = client.post("/analyze-log", json={"log_text": "ERROR nova failed"}, headers=H)
    assert r.json()["analysis"] == "answer"


@pytest.mark.parametrize("raw", [
    "password=hunter2", '{"password": "hunter2"}', "X-Auth-Token: hunter2",
    "rabbit://openstack:hunter2@controller:5672", "Authorization: Bearer hunter2"])
def test_redaction(raw):
    assert "hunter2" not in redact(raw)
