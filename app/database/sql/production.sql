CREATE TABLE IF NOT EXISTS verified_financial_facts (
 document_id text NOT NULL REFERENCES financial_documents(id),
 metric text NOT NULL, fiscal_year integer NOT NULL, scope text NOT NULL,
 currency text NOT NULL, unit text NOT NULL, amount numeric NOT NULL,
 page integer NOT NULL CHECK(page>0), evidence text NOT NULL, reviewer text NOT NULL,
 PRIMARY KEY(document_id,metric,fiscal_year,scope,currency,unit)
);
CREATE TABLE IF NOT EXISTS chat_turns (
 id bigserial PRIMARY KEY, session_id uuid NOT NULL, document_id text,
 question text NOT NULL, answer text NOT NULL, status text NOT NULL,
 created_at timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS chat_session_idx ON chat_turns(session_id,id DESC);
