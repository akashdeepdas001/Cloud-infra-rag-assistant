"""FastAPI backend."""
import hmac
import logging
import os
import shutil
import tempfile
from functools import lru_cache
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from ollama import ResponseError
from pydantic import BaseModel, Field

from .rag_engine import InfraRAGEngine

ALLOWED = (".pdf", ".docx", ".txt", ".log", ".md")
MAX_BYTES = 20 * 1024 * 1024
log = logging.getLogger("rag")


@lru_cache
def get_engine() -> InfraRAGEngine:
    return InfraRAGEngine()


def auth(x_api_key: str = Header("")):
    expected = os.getenv("API_KEY", "")
    if not expected:
        raise HTTPException(503, "Set API_KEY on the server")
    if not hmac.compare_digest(expected.encode(), x_api_key.encode()):
        raise HTTPException(401, "invalid API key")


app = FastAPI(title="Cloud Infrastructure RAG Assistant API", version="2.0.0")
protected = [Depends(auth)]


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(4, ge=1, le=10)


class LogRequest(BaseModel):
    log_text: str = Field(min_length=5, max_length=200_000)


def ask_model(fn):
    try:
        return fn()
    except (httpx.HTTPError, ConnectionError, ResponseError):
        log.exception("Ollama request failed")
        raise HTTPException(503, "Model unavailable. Is Ollama running and the model pulled?")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload", dependencies=protected)
def upload(file: UploadFile = File(...), engine=Depends(get_engine)):
    name = Path((file.filename or "").replace("\\", "/")).name
    if not name.lower().endswith(ALLOWED):
        raise HTTPException(400, f"Unsupported file type. Allowed: {ALLOWED}")
    if (file.size or 0) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 20 MB")
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(name).suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
    try:
        return {"filename": name, "chunks_indexed": engine.ingest_file(tmp.name, name)}
    except Exception as e:
        log.exception("indexing failed")
        raise HTTPException(422, f"Could not index file: {e}")
    finally:
        os.remove(tmp.name)


@app.get("/documents", dependencies=protected)
def documents(engine=Depends(get_engine)):
    return engine.documents()


@app.delete("/documents/{name}", dependencies=protected)
def delete(name: str, engine=Depends(get_engine)):
    if not engine.delete(name):
        raise HTTPException(404, "document not found")
    return {"deleted": name}


@app.post("/ask", dependencies=protected)
def ask(req: QueryRequest, engine=Depends(get_engine)):
    return ask_model(lambda: engine.query(req.question, req.top_k))


@app.post("/analyze-log", dependencies=protected)
def analyze(req: LogRequest, engine=Depends(get_engine)):
    return ask_model(lambda: engine.analyze_log(req.log_text))
