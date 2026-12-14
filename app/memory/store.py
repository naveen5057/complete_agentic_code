from app.database.connection import connect
from app.observability.tracing import traced


@traced("memory.load")
def history(session_id, document_id):
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT question,answer FROM chat_turns WHERE session_id=%s AND document_id IS NOT DISTINCT FROM %s AND status NOT IN (%s,%s) ORDER BY id DESC LIMIT 4",
            (session_id, document_id, "abstained", "conversational"),
        )
        return [dict(question=q, answer=a) for q, a in reversed(cur.fetchall())]


@traced("memory.save")
def save(session_id, document_id, question, result):
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO chat_turns(session_id,document_id,question,answer,status) VALUES (%s,%s,%s,%s,%s)",
            (session_id, document_id, question, result["answer"], result["status"]),
        )
