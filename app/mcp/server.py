import os
from mcp.server.fastmcp import FastMCP
from app.retrieval.service import retrieve
from app.database.repository import get_table
from app.financial.service import lookup
from app.validation.financial import reconcile
from app.observability.tracing import setup, traced
from app.observability.logging import setup_logging

mcp = FastMCP(
    "financial-rag",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", "8080")),
    stateless_http=True,
    json_response=True,
    
)


@mcp.tool()
@traced("mcp.search")
def search_financial_documents(question: str, document_id: str, k: int = 5) -> list:
    """Find textual evidence in the selected document."""
    if not document_id or not 1 <= k <= 10:
        raise ValueError("Invalid scope or k")
    return retrieve(question, document_id, k)


@mcp.tool()
@traced("mcp.table")
def get_financial_table(document_id: str, table_number: int) -> dict:
    """Read a known table number; extracted data is unverified."""
    return get_table(document_id, table_number)


@mcp.tool()
@traced("mcp.fact")
def query_verified_financial_facts(
    document_id: str,
    metric: str,
    fiscal_year: int,
    scope: str,
    currency: str,
    unit: str,
) -> dict:
    """Read a reviewed fact using exact dimensions."""
    return lookup(document_id, metric, fiscal_year, scope, currency, unit)


@mcp.tool()
@traced("mcp.balance")
def validate_balance_sheet(assets: str, liabilities: str, equity: str) -> dict:
    return reconcile(assets, liabilities, equity)


if __name__ == "__main__":
    setup_logging("mcp")
    setup()
    mcp.run(transport="streamable-http")
