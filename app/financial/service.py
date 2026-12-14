from app.database.connection import connect
from app.observability.tracing import traced


@traced("financial.sql_lookup")
def lookup(document_id, metric, fiscal_year, scope, currency, unit):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute(
            "SELECT amount,page,evidence,reviewer FROM verified_financial_facts WHERE document_id=%s AND metric=%s AND fiscal_year=%s AND scope=%s AND currency=%s AND unit=%s",
            (document_id, metric, fiscal_year, scope, currency, unit),
        )
        row = cur.fetchone()
    if not row:
        return {
            "status": "abstained",
            "answer": "No reviewed fact matches these dimensions.",
            "sources": [],
        }
    amount, page, evidence, reviewer = row
    return {
        "status": "reviewed_fact",
        "answer": f"{metric} for FY {fiscal_year} ({scope}): {amount} {currency} {unit}. [S1]",
        "sources": [
            {
                "content": evidence,
                "metadata": {
                    "pages": [page],
                    "document_id": document_id,
                    "reviewer": reviewer,
                    "type": "reviewed_fact",
                },
            }
        ],
    }
