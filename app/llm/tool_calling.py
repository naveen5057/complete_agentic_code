import os, httpx
from app.observability.tracing import traced


@traced("llm.agent")
async def invoke(messages, tools=None):
    payload = {
        "model": os.getenv("OLLAMA_MODEL", "qwen2.5:7b"),
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 1000},
    }
    if tools:
        payload["tools"] = tools
    async with httpx.AsyncClient(timeout=180) as c:
        r = await c.post(
            os.getenv("OLLAMA_URL", "http://127.0.0.1:11434") + "/api/chat",
            json=payload,
        )
        r.raise_for_status()
        return r.json()["message"]
