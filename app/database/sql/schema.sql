CREATE TABLE IF NOT EXISTS financial_documents (
 id text PRIMARY KEY, filename text NOT NULL
);
CREATE TABLE IF NOT EXISTS financial_tables (
 document_id text NOT NULL REFERENCES financial_documents(id) ON DELETE CASCADE,
 table_number integer NOT NULL, data jsonb NOT NULL, metadata jsonb NOT NULL,
 PRIMARY KEY(document_id, table_number)
);
