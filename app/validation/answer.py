from app.observability.tracing import traced
import re


@traced("validation.answer.validate_answer")
def validate_answer(answer, sources):
    # Conservative gate, not semantic entailment or financial certification.
    refs = set(re.findall(r"\[S(\d+)\]", answer))
    valid = {str(i) for i in range(1, len(sources) + 1)}
    if not refs or not refs <= valid:
        return False
    cited = " ".join(sources[int(i) - 1]["content"] for i in refs)
    pattern = r"(?<!\w)[+-]?\d[\d,]*(?:\.\d+)?"
    clean = re.sub(r"\[S\d+\]", "", answer)
    numbers = lambda s: {n.replace(",", "") for n in re.findall(pattern, s)}
    return numbers(clean) <= numbers(cited)
