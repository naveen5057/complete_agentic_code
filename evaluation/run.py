import argparse, json, os
from pathlib import Path
import requests
from app.core import config


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--document-id", required=True)
    p.add_argument("--dataset", default="evaluation/golden.jsonl")
    a = p.parse_args()
    from ragas import EvaluationDataset, evaluate
    from ragas.metrics import (
        Faithfulness,
        AnswerRelevancy,
        LLMContextRecall,
        LLMContextPrecisionWithReference,
    )
    from ragas.llms import LangchainLLMWrapper
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from langchain_ollama import ChatOllama, OllamaEmbeddings

    url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    judge = LangchainLLMWrapper(
        ChatOllama(
            model=os.getenv("EVAL_MODEL", "qwen2.5:7b"), base_url=url, temperature=0
        )
    )
    emb = LangchainEmbeddingsWrapper(
        OllamaEmbeddings(model="nomic-embed-text", base_url=url)
    )
    rows = []
    abstentions = []
    for line in Path(a.dataset).read_text().splitlines():
        item = json.loads(line)
        r = requests.post(
            os.getenv("API_URL", "http://127.0.0.1:8000") + "/ask",
            headers={"X-API-Key": os.environ["API_KEY"]},
            json={"question": item["question"], "document_id": a.document_id},
            timeout=240,
        )
        r.raise_for_status()
        out = r.json()
        if item["kind"] == "abstention":
            abstentions.append(out["status"] == "abstained")
            continue
        rows.append(
            dict(
                user_input=item["question"],
                response=out["answer"],
                reference=item["reference"],
                retrieved_contexts=[s["content"] for s in out["sources"]],
                reference_contexts=item["reference_contexts"],
            )
        )
    result = evaluate(
        EvaluationDataset.from_list(rows),
        metrics=[
            Faithfulness(),
            AnswerRelevancy(),
            LLMContextRecall(),
            LLMContextPrecisionWithReference(),
        ],
        llm=judge,
        embeddings=emb,
        raise_exceptions=True,
    )
    result.to_pandas().to_csv("evaluation/results.csv", index=False)
    print(result)
    print("Abstention checks:", abstentions)


if __name__ == "__main__":
    main()
