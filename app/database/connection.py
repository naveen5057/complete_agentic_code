import os
import psycopg
from app.core import config


def connect():
    conn = psycopg.connect(
        os.environ["DATABASE_URL"],
        connect_timeout=5,
        options="-c statement_timeout=30000",
    )
    return conn
