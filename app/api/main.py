import asyncio
import hmac
import logging
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from fastapi import FastAPI, File, HTTPException, UploadFile

from app.agents.workflow import graph
from app.database.repository import list_documents
from app.ingestion.service import ingest
from app.observability.logging import setup_logging
from app.retrieval.service import retrieve
from app.validation.financial import reconcile

setup_logging("api")
from fastapi import Depends, Header

from app.api.schemas import FactQuery
from app.financial.service import lookup
from app.memory.store import history, save
from app.observability.tracing import setup, traced

setup()


def authenticate(x_api_key: str = Header(default="")):
    expected = os.getenv("API_KEY", "")
    if not expected or not hmac.compare_digest(expected, x_api_key):
        raise HTTPException(401, "Unauthorized")


app = FastAPI(dependencies=[Depends(authenticate)], title="Local Financial RAG")

ingest_lock = Lock()

from app.api.schemas import Balance, Query


@app.get("/documents")
def documents():
    return list_documents()


@app.post("/ingest")
def upload(file: UploadFile = File(...)):
    data = file.file.read(50 * 1024 * 1024 + 1)
    if len(data) > 50 * 1024 * 1024 or not data.startswith(b"%PDF-"):
        raise HTTPException(400, "Expected PDF up to 50 MB")
    with ingest_lock, TemporaryDirectory() as tmp:
        path = Path(tmp) / Path(file.filename or "upload.pdf").name
        path.write_bytes(data)
        ingest(path)
    return {"status": "indexed"}


@app.post("/search")
def search(q: Query):
    return retrieve(q.question, q.document_id)


@app.post("/ask")
@traced("api.ask")
async def ask(q: Query):
    start = time.perf_counter()
    state = q.model_dump(exclude={"session_id"})
    if q.session_id:
        state["history"] = await asyncio.to_thread(history, q.session_id, q.document_id)
    result = await graph.ainvoke(state)
    if q.session_id:
        await asyncio.to_thread(save, q.session_id, q.document_id, q.question, result)
    elapsed = round((time.perf_counter() - start) * 1000, 2)
    logging.getLogger(__name__).info(
        "ask status=%s calls=%s duration_ms=%s",
        result["status"],
        result.get("tool_call_count", 0),
        elapsed,
    )
    return {
        "answer": result["answer"],
        "status": result["status"],
        "sources": result.get("sources", []),
        "execution": {
            "iteration_count": result.get("iteration_count", 0),
            "tool_call_count": result.get("tool_call_count", 0),
            "latency_ms": elapsed,
            "tools": result.get("tool_execution_log", []),
        },
    }


@app.post("/facts/query")
def facts(q: FactQuery):
    return lookup(**q.model_dump())


@app.post("/reconcile")
def balance(q: Balance):
    try:
        return reconcile(**q.model_dump())
    except ValueError as e:
        raise HTTPException(400, str(e))
