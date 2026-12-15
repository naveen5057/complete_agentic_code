from app.database.search import candidates
from app.embeddings.model import embed_query
from app.observability.tracing import traced
from app.retrieval.fusion import fuse
from app.retrieval.rerank import rerank


@traced("retrieval.service.retrieve")
def retrieve(query, document_id=None, k=5):
    dense, sparse = candidates(query, embed_query(query), document_id)
    return rerank(query, fuse([dense,sparse])[:30], k)

