from mcp.server.fastmcp import FastMCP
from app.retrieval.service import retrieve
from app.validation.financial import reconcile
from app.database.repository import get_table
import os
mcp = FastMCP(
    "Financial RAG MCP Server",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", "8080"))
)

@mcp.tool()
def search_financial_documents(question:str,document_id:str|None=None)->list:
    return retrieve(question,document_id)

@mcp.tool()
def get_financial_table(document_id:str,table_number:int)->dict:
    return get_table(document_id, table_number)

@mcp.tool()
def validate_balance_sheet(assets:str,liabilities:str,equity:str)->dict:
    return reconcile(assets,liabilities,equity)
from app.observability.tracing import setup
if __name__=='__main__': setup(); mcp.run(transport='streamable-http')

