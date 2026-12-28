# AI-Powered Cloud Infrastructure RAG Assistant

Ask questions about your infrastructure manuals and get answers with citations, or paste an
error log for root cause and remediation steps. Models run locally through Ollama.

    Streamlit UI -> FastAPI -> redaction -> ChromaDB (MiniLM embeddings) -> Ollama

## Features
- PDF, DOCX, TXT, LOG and MD upload; re-upload replaces, documents can be deleted
- Citations with page numbers; says "not found" instead of guessing on weak matches
- Log analyzer that also pulls related documentation, with report download
- Best-effort secret redaction, API key, upload limits
- Sample documents and a retrieval check (`python evaluate.py`)

## Run with Docker

    cp .env.example .env        # set API_KEY
    docker compose up -d --build
    docker compose exec ollama ollama pull llama3.1

UI: http://localhost:8501, API docs: http://localhost:8000/docs

## Limits
- Review every suggested command before running it
- Redaction misses some secrets: do not upload confidential or employer documents without permission
- Scanned PDFs need OCR; one shared key, no per-user document access
- The first run downloads the embedding model and the LLM (several GB)
