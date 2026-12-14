import hashlib
from pathlib import Path

from app.chunking.token import chunk_sections
from app.database.repository import save_document
from app.embeddings.model import embed_documents, encoder
from app.extraction.pdf import extract
from app.observability.tracing import traced


@traced("ingestion.service.ingest")
def ingest(path):
    path = Path(path)
    document_id = hashlib.sha256(path.read_bytes()).hexdigest()
    sections, tables = extract(path, document_id)
    chunks = chunk_sections(sections, encoder().tokenizer)
    if not chunks:
        raise ValueError('No searchable content extracted')
    vectors = embed_documents([c[0] for c in chunks])
    save_document(document_id, path, chunks, vectors, tables)
    print(f'Ingested {len(chunks)} chunks and {len(tables)} tables: {document_id}')

