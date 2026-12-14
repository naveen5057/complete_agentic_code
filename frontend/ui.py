import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
import requests
import logging, time
from app.observability.logging import setup_logging

setup_logging("frontend")
import uuid
import streamlit as st

st.set_page_config(page_title="Financial Document Assistant", layout="wide")
base = os.getenv("API_URL", "http://127.0.0.1:8000")
st.title("Financial Document Assistant")
st.caption("Local RAG · Extracted financial values are unverified")


def call(method, path, **kwargs):
    r = requests.request(
        method,
        base + path,
        timeout=900,
        headers={"X-API-Key": os.getenv("API_KEY", "")},
        **kwargs,
    )
    r.raise_for_status()
    return r.json()


with st.sidebar:
    st.header("Documents")
    file = st.file_uploader("Upload financial PDF", type=["pdf"])
    if st.button("Extract and index", disabled=file is None):
        try:
            with st.spinner("Extracting and embedding…"):
                call(
                    "POST",
                    "/ingest",
                    files={"file": (file.name, file.getvalue(), "application/pdf")},
                )
            st.success("Indexed")
        except requests.RequestException as e:
            logging.getLogger(__name__).warning(
                "Request failed type=%s", type(e).__name__
            )
            st.error("Backend request failed")
    try:
        docs = call("GET", "/documents")
    except requests.RequestException as e:
        logging.getLogger(__name__).warning("Request failed type=%s", type(e).__name__)
        st.error("Backend request failed")
        st.stop()
    labels = {d["id"]: d["filename"] + " · " + d["id"][:8] for d in docs}
    selected = st.selectbox(
        "Search scope",
        [None, *labels],
        format_func=lambda x: labels.get(x, "Select a document"),
    )
    if st.button("Clear chat"):
        st.session_state.history = []
        st.session_state.session_id = str(uuid.uuid4())
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "history" not in st.session_state:
    st.session_state.history = []


def render(result):
    st.markdown(result["answer"])
    status = result.get("status", "unknown")
    if status == "conversational":
        return
    if status == "abstained":
        st.warning("Insufficient evidence or validation failed.")
    elif status == "basic_checks_passed_unverified":
        st.info("Basic checks passed; financial correctness is not certified.")
    else:
        st.caption(status)
    execution = result.get("execution")
    if execution is not None:
        with st.expander("Agent execution details"):
            a, b, c = st.columns(3)
            a.metric("Agent iterations", execution.get("iteration_count", 0))
            b.metric("MCP calls", execution.get("tool_call_count", 0))
            c.metric("Response time", f"{execution.get('latency_ms', 0) / 1000:.2f}s")
            events = execution.get("tools", [])
            if events:
                st.dataframe(events, hide_index=True, use_container_width=True)
            else:
                st.info("No MCP calls reported.")
    for i, source in enumerate(result.get("sources", []), 1):
        m = source.get("metadata") or {}
        with st.expander(
            f"S{i} · {m.get('filename', 'Financial evidence')} · pages {m.get('pages', [])} · {m.get('type', 'document')}"
        ):
            st.text(source.get("content", ""))
            st.json(m)
            st.caption(
                " | ".join(
                    f"{k}: {source[k]:.4f}"
                    for k in ("rrf", "rerank_score")
                    if isinstance(source.get(k), (int, float))
                )
            )


for q, result in st.session_state.history:
    with st.chat_message("user"):
        st.write(q)
    with st.chat_message("assistant"):
        render(result)
if q := st.chat_input("Ask about your financial documents"):
    with st.chat_message("user"):
        st.write(q)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Agent collecting evidence through MCP…"):
                result = call(
                    "POST",
                    "/ask",
                    json={
                        "question": q,
                        "document_id": selected,
                        "session_id": st.session_state.session_id,
                    },
                )
            logging.getLogger(__name__).info(
                "Chat completed status=%s", result.get("status")
            )
            render(result)
            st.session_state.history.append((q, result))
        except requests.RequestException as e:
            logging.getLogger(__name__).warning(
                "Request failed type=%s", type(e).__name__
            )
            st.error("Backend request failed")
