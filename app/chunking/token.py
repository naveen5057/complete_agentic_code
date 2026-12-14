from app.observability.tracing import traced


@traced("chunking.token.chunk_sections")
def chunk_sections(sections, tokenizer, limit=384, overlap=64):
    chunks = []
    for text, meta in sections:
        prefix = f"Section: {meta['section']}\n" if meta["section"] else ""
        # Reserve space for headings and special tokens; cap long headings.
        prefix_ids = tokenizer.encode(prefix, add_special_tokens=False)[:64]
        prefix = (
            tokenizer.decode(prefix_ids, skip_special_tokens=True) + "\n"
            if prefix_ids
            else ""
        )
        budget = limit - len(tokenizer.encode(prefix, add_special_tokens=False)) - 8
        ids = tokenizer.encode(text, add_special_tokens=False)
        start = 0
        while start < len(ids):
            end = min(start + budget, len(ids))
            # Preserve original extracted characters whenever the item fits.
            body = (
                text
                if start == 0 and end == len(ids)
                else tokenizer.decode(ids[start:end], skip_special_tokens=True)
            )
            content = prefix + body
            chunks.append((content, dict(meta, token_start=start, token_end=end)))
            if end == len(ids):
                break
            start = end - overlap
    return chunks
