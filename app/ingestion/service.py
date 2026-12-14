from app.observability.tracing import traced
import hashlib
from pathlib import Path
from app.extraction.pdf import extract
from app.chunking.token import chunk_sections
from app.embeddings.model import encoder, embed_documents
from app.database.repository import save_document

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

