from app.observability.tracing import traced
from psycopg.types.json import Jsonb
from app.database.connection import connect
from app.database.opensearch.repository import save_chunks


@traced("database.repository.save_document")
def save_document(document_id, path, chunks, vectors, tables):
    with connect() as conn, conn.cursor() as cur:
        # Serialize writes for the same document across cooperating processes.
        cur.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (document_id,)
        )
        cur.execute(
            "INSERT INTO financial_documents VALUES (%s,%s) ON CONFLICT (id) DO UPDATE SET filename=EXCLUDED.filename",
            (document_id, path.name),
        )
        cur.execute("DELETE FROM financial_tables WHERE document_id=%s", (document_id,))
        cur.executemany(
            "INSERT INTO financial_tables VALUES (%s,%s,%s,%s)",
            [(document_id, n, Jsonb(data), Jsonb(meta)) for n, data, meta in tables],
        )
        save_chunks(document_id, chunks, vectors)


def list_documents():
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT id,filename FROM financial_documents ORDER BY filename")
        return [dict(id=i, filename=f) for i, f in cur.fetchall()]


def get_table(document_id, table_number):
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT data,metadata FROM financial_tables WHERE document_id=%s AND table_number=%s",
            (document_id, table_number),
        )
        row = cur.fetchone()
    return {"data": row[0], "metadata": row[1]} if row else {"error": "Not found"}
