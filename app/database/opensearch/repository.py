from opensearchpy.helpers import bulk
from app.observability.tracing import traced
from .connection import client, index_name
from .index import ensure_index


@traced("opensearch.index_chunks")
def save_chunks(document_id, chunks, vectors):
    if not chunks or len(chunks) != len(vectors):
        raise ValueError("Invalid chunk/vector count")
    ensure_index()
    c = client()
    name = index_name()
    actions = []
    for i, ((content, metadata), vector) in enumerate(zip(chunks, vectors)):
        values = [float(x) for x in vector]
        if len(values) != 384:
            raise ValueError("Expected 384 dimensions")
        actions.append(
            {
                "_index": name,
                "_id": f"{document_id}_{i}",
                "_source": {
                    "document_id": document_id,
                    "content": content,
                    "metadata": metadata,
                    "embedding": values,
                },
            }
        )
    bulk(c, actions, refresh="wait_for", raise_on_error=True)
    # Remove obsolete tail chunks only after successful indexing.
    result = c.delete_by_query(
        index=name,
        body={
            "query": {
                "bool": {
                    "filter": [{"term": {"document_id": document_id}}],
                    "must_not": [{"ids": {"values": [a["_id"] for a in actions]}}],
                }
            }
        },
        refresh=True,
    )
    if (
        result.get("failures")
        or result.get("version_conflicts")
        or result.get("timed_out")
    ):
        raise RuntimeError("Incomplete stale chunk cleanup")
