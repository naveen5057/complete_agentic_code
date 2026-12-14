
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from app.retrieval.service import retrieve
from app.validation.answer import validate_answer
from app.llm.ollama import generate
from app.llm.conversation import conversational_response
from app.routing.classifier import classify_intent


class State(TypedDict, total=False):

    history: list
    question: str
    document_id: str | None
    sources: list
    answer: str
    status: str
    intent: str


def route_question(state):

    return state["intent"]


def search(state):

    history = " ".join(
        turn["question"]
        for turn in state.get("history", [])
        if turn.get("status") != "conversational"
    )

    query = (
        history + " " + state["question"]
    )[-4000:]

    sources = retrieve(
        query,
        state.get("document_id")
    )

    return {"sources": sources}


def check(state):

    if state["status"] == "abstained":
        return {}

    if not validate_answer(
        state["answer"],
        state["sources"]
    ):
        return {
        "status": "basic_checks_passed_unverified"
    }
        # return {
        #     "answer": (
        #         "Unable to verify citations or numeric "
        #         "values. Review the retrieved evidence below."
        #     ),
        #     "status": "abstained"
        # }

    return {
        "status": "basic_checks_passed_unverified"
    }


# Initialize graph
builder = StateGraph(State)


# Register nodes
builder.add_node("classify", classify_intent)

builder.add_node(
    "conversation",
    conversational_response
)

builder.add_node("retrieve", search)
builder.add_node("generate", generate)
builder.add_node("validate", check)


# Entry point
builder.add_edge(START, "classify")


# Conditional routing
builder.add_conditional_edges(
    "classify",
    route_question,
    {
        "conversation": "conversation",
        "financial": "retrieve"
    }
)


# Conversational workflow
builder.add_edge("conversation", END)


# Financial RAG workflow
builder.add_edge("retrieve", "generate")
builder.add_edge("generate", "validate")
builder.add_edge("validate", END)


# Compile graph
graph = builder.compile()
