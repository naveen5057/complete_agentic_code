from opensearchpy.exceptions import RequestError
from .connection import client, index_name

MAPPING = {
    "settings": {
        "index": {"knn": True, "number_of_shards": 1, "number_of_replicas": 0}
    },
    "mappings": {
        "properties": {
            "document_id": {"type": "keyword"},
            "content": {"type": "text", "similarity": "BM25"},
            "metadata": {"type": "object", "enabled": False},
            "embedding": {
                "type": "knn_vector",
                "dimension": 384,
                "method": {
                    "name": "hnsw",
                    "engine": "lucene",
                    "space_type": "cosinesimil",
                    "parameters": {"m": 16, "ef_construction": 128},
                },
            },
        }
    },
}


def ensure_index():
    c = client()
    name = index_name()
    if not c.indices.exists(index=name):
        try:
            c.indices.create(index=name, body=MAPPING)
        except RequestError as exc:
            if exc.error != "resource_already_exists_exception":
                raise
    props = c.indices.get_mapping(index=name)[name]["mappings"]["properties"]
    if props["embedding"]["dimension"] != 384:
        raise ValueError("Incompatible embedding dimension; use a new index")
