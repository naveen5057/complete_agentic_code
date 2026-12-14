import os
import requests

from app.observability.tracing import traced


@traced("llm.conversation.generate")
def conversational_response(state):

    payload = {
        "model": os.getenv(
            "OLLAMA_MODEL", "qwen2.5:7b"
        ),
        "stream": False,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a friendly financial document "
                    "assistant. Respond naturally to greetings "
                    "and explain your capabilities when asked. "
                    "Do not invent financial facts. "
                    "Keep conversational responses concise."
                )
            },
            {
                "role": "user",
                "content": state["question"]
            }
        ],
        "options": {
            "temperature": 0.3,
            "num_predict": 200
        }
    }

    url = os.getenv(
        "OLLAMA_URL",
        "http://127.0.0.1:11434"
    ).rstrip("/")

    response = requests.post(
        f"{url}/api/chat",
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    return {
        "answer": response.json()["message"]["content"],
        "sources": [],
        "status": "conversational"
    }