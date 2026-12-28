"""Retrieval check: does the expected document appear in the results? No LLM needed."""
import json
import sys
import tempfile
from pathlib import Path

from backend.rag_engine import InfraRAGEngine

root = Path(__file__).parent / "samples"
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    engine = InfraRAGEngine(llm=object(), persist_dir=tmp)
    for doc in (root / "docs").iterdir():
        engine.ingest_file(str(doc), doc.name)
    cases = json.loads((root / "questions.json").read_text())
    passed = 0
    for case in cases:
        found = [d.metadata["source"] for d, _ in engine.retrieve(case["question"], 2)]
        ok = case["source"] in found
        passed += ok
        print("PASS" if ok else "FAIL", case["question"], found)
print(f"Hit rate: {passed}/{len(cases)}")
sys.exit(0 if passed / len(cases) >= 0.8 else 1)
