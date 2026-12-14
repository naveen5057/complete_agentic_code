from app.observability.tracing import traced
from functools import lru_cache
from threading import RLock
from sentence_transformers import SentenceTransformer
from app.core.config import MODEL

lock = RLock()


@lru_cache(maxsize=1)
def encoder():
    return SentenceTransformer(MODEL, device="cpu")


@traced("embeddings.model.embed_query")
def embed_query(query):
    with lock:
        return encoder().encode(
            "Represent this sentence for searching relevant passages: " + query,
            normalize_embeddings=True,
        )


@traced("embeddings.model.embed_documents")
def embed_documents(texts):
    with lock:
        return encoder().encode(
            texts, normalize_embeddings=True, batch_size=16, show_progress_bar=True
        )
