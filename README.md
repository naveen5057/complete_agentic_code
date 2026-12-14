# Financial RAG v3 — modular local application
Run all commands from the project root. Python 3.11 recommended.

```bash
brew install tesseract ollama
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```
Set DATABASE_URL in .env. PostgreSQL must have pgvector installed server-side. For a new database run `app/database/sql/schema.sql` and `app/database/sql/migration.sql` using psql or your SQL client. Existing v2 database needs no migration.

Start `ollama serve` in a terminal and run `ollama pull qwen2.5:3b` in another. Then start each service from the root with venv active:

```bash
python3 -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
python3 -m streamlit run frontend/ui.py --server.address 127.0.0.1
python3 -m app.mcp.server
```
MCP is optional. UI: http://localhost:8501. API: http://localhost:8000/docs.
CLI: `python -m scripts.cli ingest report.pdf` or `python -m scripts.cli search "revenue" --k 5` (now hybrid search).
Tests: `python -m unittest discover -s tests -v`.

Architecture: API -> ingestion or LangGraph -> retrieval -> embedding/database/fusion/reranker. MCP shares the services directly. Config loads root .env. Images are saved in root output/. Existing SQL schema is unchanged. Model downloads require internet on first run. The app is local-only, without authentication. Financial extraction is unverified; numeric checks are heuristic, not certification. Chat history is display-only. No automatic chart interpretation or cross-page table reconstruction. Full integration has not been tested against live PostgreSQL or model runtimes.


## V4 production-oriented extension (not production certified)
Install requirements as before. Run schema.sql and migration.sql if not already installed, then run app/database/sql/production.sql against the existing database. Set API_KEY in .env to a strong random secret (python -c 'import secrets; print(secrets.token_urlsafe(32))'). API calls require X-API-Key. Start API and UI as in V3. This is single trusted operator only; do not expose API, UI or MCP publicly. MCP is loopback-only and does not enforce API key. Chat memory is scoped by session UUID and document, not by authenticated user. Clear chat starts a new session but does not delete stored history. Configure retention and access control before shared deployment.

### Reviewed SQL facts
Use `python -m scripts.review_fact --document-id HASH --metric revenue --fiscal-year 2025 --scope consolidated --currency INR --unit crore --amount 1200 --page 15 --evidence 'FY 2025 revenue: 1200 INR crore' --reviewer operator` only after comparing with the actual PDF. POST /facts/query with document_id, metric, fiscal_year, scope, currency, unit. No arbitrary SQL or automatic fact verification. The chat RAG path remains separate from this explicit SQL endpoint. Existing extracted tables are unverified.

### Tracing
`docker compose -f compose.observability.yml up -d` then set OTEL_ENABLED=true and restart API. Open http://localhost:16686. Spans omit raw content; Jaeger is ephemeral local development storage. Image availability not tested. CLI/MCP tracing requires explicit setup (API initializes it). No metrics dashboard or distributed propagation configured.

### Evaluation
The golden JSONL is synthetic starter data, not a validated benchmark. Create a matching PDF or replace rows with independently reviewed answers and evidence from your own document. Install evaluation/requirements.txt in a separate environment if dependencies conflict. Pull qwen2.5:7b and nomic-embed-text in Ollama. Run `python -m evaluation.run --document-id HASH` from project root with API running. Results CSV contains RAGAS scores; abstention checks printed separately. Local judge can fail structured outputs; scores are not certification. No automatic release gate yet.

### Remaining production blockers
End-to-end tests against real PDFs, PostgreSQL, Ollama and RAGAS; dependency lock and vulnerability scan; tenant isolation, TLS, secrets rotation, upload sandbox, durable jobs, backups, monitoring/alerts, review workflow, retention, semantic numerical validation, load testing. Do not use for autonomous financial decisions. Existing numeric citation checks are heuristic.

## OpenSearch edition — overrides older vector setup above
PostgreSQL remains required for documents, raw tables, reviewed facts and memory. pgvector is NOT required for fresh installations. Run schema.sql and production.sql (migration.sql is now a no-op). Existing V4 databases need no schema changes. Start Docker with `docker compose -f compose.opensearch.yml up -d`; optionally add `--profile dashboards` before `up`. Check `curl http://127.0.0.1:9200/_cluster/health?pretty`. Set OPENSEARCH_URL and OPENSEARCH_INDEX in .env. Index is created automatically. Security disabled, loopback only; not for public deployment. If Docker reports vm.max_map_count too low, configure its Linux VM to at least 262144. Allow adequate Docker memory.

Existing V4 users: stop API/MCP and ingestion, back up both stores, run `python -m scripts.migrate_vectors` against the old database. This copies existing 384-dimensional embeddings and metadata without re-embedding; assumes the original BGE model. Old PostgreSQL vectors are untouched. Alternatively re-ingest original PDFs. Do not change embedding models without rebuilding the index. Start API/UI as above. Search now uses OpenSearch Lucene HNSW and BM25, with existing RRF/reranking. Metadata is retained in _source; document_id is indexed for filtering. Other metadata fields are not searchable in this edition.

Cross-store writes are not atomic: failed ingestion can leave partial or orphaned OpenSearch chunks, or a SQL commit failure can leave indexed chunks. Retry ingestion after resolving failures; do not serve traffic during migration or failed ingestion recovery. Production requires durable outbox/versioned publication, reconciliation, backups, security and live integration tests. Bulk indexing and cleanup are traced. Existing evaluation and explicit SQL facts endpoint are unchanged. No live OpenSearch integration test performed.

## V5 agentic upgrade (local trusted operator)
Copy existing .env, add settings from .env.example, use existing PostgreSQL and OpenSearch index. No reingestion required. Start Ollama with qwen2.5:7b, existing infrastructure, then `docker compose up --build -d`. Or run `python -m app.mcp.server`, `python -m uvicorn app.api.main:app`, and `python -m streamlit run frontend/ui.py` in separate terminals. Select a document before financial chat. Docker uses host.docker.internal for infrastructure; ensure host services are reachable. Do not expose unauthenticated MCP or OpenSearch publicly. MCP host validation may require an SDK-specific trusted-host configuration for Docker service DNS.

Agent uses bounded sequential MCP calls, tool allowlist, JSON schema validation, document scope override, duplicate detection and mandatory basic citation/numeric checks. No direct retrieval fallback for chat. Existing /search and ingestion remain direct. Greetings bypass MCP. Tool selection depends on Ollama model support. Financial calculations and semantic claim verification are not implemented in agent path; balance reconciliation remains separately exposed. Reviewed facts must be populated manually. No multi-user authorization, no strict semantic evidence sufficiency, no distributed trace propagation or live UI streaming. Existing RAGAS runner uses HTTP and remains compatible. 

Logs: logs/api.log, logs/mcp.log, logs/frontend.log; 5 MiB rotation with 3 backups per service, console output too. `tail -f logs/api.log logs/mcp.log logs/frontend.log`. Logs intentionally omit questions, tool arguments and document contents in application messages. Third-party logs may still contain sensitive data; protect the folder. One process per service recommended. Set LOG_LEVEL=DEBUG only for local troubleshooting. 
