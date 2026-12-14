from app.observability.tracing import traced
from .connection import client, index_name
from .index import ensure_index


def queries(query, vector, document_id=None, k=30):
    filters = [{"term": {"document_id": document_id}}] if document_id else []
    knn = {"vector": [float(x) for x in vector], "k": k}
    if filters:
        knn["filter"] = filters[0]
    common = {"size": k, "_source": ["content", "metadata", "document_id"]}
    return (
        {**common, "query": {"knn": {"embedding": knn}}},
        {
            **common,
            "query": {
                "bool": {"must": [{"match": {"content": query}}], "filter": filters}
            },
        },
    )


def rows(response):
    if response.get("timed_out") or response.get("_shards", {}).get("failed"):
        raise RuntimeError("Incomplete OpenSearch response")
    return [
        (h["_id"], h["_source"]["content"], h["_source"]["metadata"], h["_score"])
        for h in response["hits"]["hits"]
    ]


@traced("opensearch.candidates")
def candidates(query, v, document_id=None):
    ensure_index()
    c = client()
    dense, sparse = queries(query, v, document_id)
    return rows(c.search(index=index_name(), body=dense)), rows(
        c.search(index=index_name(), body=sparse)
    )
