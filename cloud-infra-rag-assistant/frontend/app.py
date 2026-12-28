import os
from urllib.parse import quote

import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Cloud Infra RAG Assistant", layout="wide")
st.title("Cloud Infrastructure RAG Assistant")


def call(method, path, **kw):
    try:
        r = requests.request(method, API + path, headers={"X-API-Key": key}, timeout=300, **kw)
    except requests.RequestException as e:
        st.error(f"Cannot reach the API: {e}")
        return None
    if not r.ok:
        st.error(r.text)
        return None
    return r.json()


with st.sidebar:
    key = st.text_input("API key", type="password")
    st.header("Documents")
    f = st.file_uploader("PDF, DOCX, TXT, LOG or MD", type=["pdf", "docx", "txt", "log", "md"])
    if f and st.button("Index document"):
        with st.spinner("Indexing..."):
            data = call("POST", "/upload", files={"file": (f.name, f.getvalue())})
        if data:
            st.success(f"Indexed {data['chunks_indexed']} chunks from {data['filename']}")
    if key:
        for name, count in (call("GET", "/documents") or {}).items():
            st.write(f"{name} ({count} chunks)")
            if st.button("Delete", key="del-" + name):
                call("DELETE", "/documents/" + quote(name))
                st.rerun()

qa, logs = st.tabs(["Ask documentation", "Error-log analyzer"])

with qa:
    question = st.text_input("Ask about OpenStack, Linux, manuals or configs")
    if st.button("Answer") and question:
        with st.spinner("Searching and generating..."):
            data = call("POST", "/ask", json={"question": question})
        if data:
            st.write(data["answer"])
            for s in data["sources"]:
                with st.expander(f"{s['source']} (page {s['page']}, distance {s['distance']})"):
                    st.text(s["snippet"])

with logs:
    text = st.text_area("Paste Linux, OpenStack, Kubernetes or Docker error logs", height=220)
    if st.button("Analyze") and text:
        with st.spinner("Analyzing..."):
            data = call("POST", "/analyze-log", json={"log_text": text})
        if data:
            st.markdown(data["analysis"])
            if data["related"]:
                st.caption("Related documents: " + ", ".join(data["related"]))
            st.download_button("Download report", data["analysis"], "log-analysis.md")
