import asyncio
import json
import os
from contextlib import asynccontextmanager

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.observability.tracing import traced


@asynccontextmanager
async def session():
    async with streamablehttp_client(
        os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8080/mcp")
    ) as (r, w, _):
        async with ClientSession(r, w) as s:
            await s.initialize()
            yield s


@traced("mcp.client.call")
async def call(s, name, args):
    result = await asyncio.wait_for(
        s.call_tool(name, arguments=args), float(os.getenv("MCP_TIMEOUT", "60"))
    )
    if result.isError:
        raise RuntimeError("Tool failed")
    data = getattr(result, "structuredContent", None)
    if data is not None:
        return (
            data["result"]
            if isinstance(data, dict) and set(data) == {"result"}
            else data
        )
    values = [json.loads(c.text) for c in result.content if c.type == "text"]
    return values[0] if len(values) == 1 else values
