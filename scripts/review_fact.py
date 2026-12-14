"""Trusted operator only: register a manually checked source fact."""

import argparse
from decimal import Decimal
from app.database.connection import connect


def main():
    p = argparse.ArgumentParser()
    for key in (
        "document_id",
        "metric",
        "scope",
        "currency",
        "unit",
        "amount",
        "evidence",
        "reviewer",
    ):
        p.add_argument("--" + key.replace("_", "-"), required=True)
    p.add_argument("--fiscal-year", type=int, required=True)
    p.add_argument("--page", type=int, required=True)
    a = p.parse_args()
    amount = Decimal(a.amount)
    if not amount.is_finite():
        p.error("Amount must be finite")
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO verified_financial_facts(document_id,metric,fiscal_year,scope,currency,unit,amount,page,evidence,reviewer) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                a.document_id,
                a.metric,
                a.fiscal_year,
                a.scope,
                a.currency,
                a.unit,
                amount,
                a.page,
                a.evidence,
                a.reviewer,
            ),
        )


if __name__ == "__main__":
    main()
