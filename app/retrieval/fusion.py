from app.observability.tracing import traced


@traced("retrieval.fusion.fuse")
def fuse(rankings, constant=60):
    scores, records = {}, {}
    for ranking in rankings:
        for rank, (id_, content, meta, score) in enumerate(ranking, 1):
            scores[id_] = scores.get(id_, 0) + 1 / (constant + rank)
            records[id_] = dict(id=id_, content=content, metadata=meta)
    return [
        dict(records[i], rrf=scores[i])
        for i in sorted(scores, key=scores.get, reverse=True)
    ]
