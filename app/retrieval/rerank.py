from app.observability.tracing import traced
from functools import lru_cache
from threading import RLock
from sentence_transformers import CrossEncoder

lock = RLock()


@lru_cache(maxsize=1)
def reranker():
    return CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2", device="cpu")


@traced("retrieval.rerank.rerank")
def rerank(query, candidates, k):
    if not candidates:
        return []
    with lock:
        scores = reranker().predict([(query, c["content"]) for c in candidates])
    for c, s in zip(candidates, scores):
        c["rerank_score"] = float(s)
    return sorted(candidates, key=lambda c: c["rerank_score"], reverse=True)[:k]
