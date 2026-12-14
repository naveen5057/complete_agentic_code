import re

from app.observability.tracing import traced


@traced("routing.classify_intent")
def classify_intent(state):

    question = state["question"].lower().strip()

    question = re.sub(r"[^\w\s]", " ", question)
    question = " ".join(question.split())

    greetings = {
        "hi",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "how are you",
        "hi how are you",
        "hello how are you",
        "hey how are you",
        "thanks",
        "thank you",
        "bye",
        "goodbye",
        "who are you",
        "what can you do"
    }

    if question in greetings:
        return {"intent": "conversation"}

    return {"intent": "financial"}