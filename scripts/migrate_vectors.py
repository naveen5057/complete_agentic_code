"""Offline migration of existing V4 pgvector chunks; no model download needed."""

import json
from app.database.connection import connect
from app.database.opensearch.repository import save_chunks


def main():
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT DISTINCT document_id FROM financial_chunks ORDER BY document_id"
        )
        ids = [r[0] for r in cur.fetchall()]
        for doc in ids:
            cur.execute(
                "SELECT content,metadata,embedding::text FROM financial_chunks WHERE document_id=%s ORDER BY id",
                (doc,),
            )
            rows = cur.fetchall()
            save_chunks(
                doc, [(r[0], r[1]) for r in rows], [json.loads(r[2]) for r in rows]
            )
            print(f"{doc}: {len(rows)} chunks migrated")


if __name__ == "__main__":
    main()
