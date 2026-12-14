import os
from functools import lru_cache
from app.core import config
from opensearchpy import OpenSearch


@lru_cache(maxsize=1)
def client():
    return OpenSearch(
        hosts=[os.getenv("OPENSEARCH_URL", "http://127.0.0.1:9200")],
        timeout=30,
        max_retries=2,
        retry_on_timeout=True,
    )


def index_name():
    return os.getenv("OPENSEARCH_INDEX", "financial_chunks_v1")
