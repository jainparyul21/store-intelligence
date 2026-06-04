import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.environ.get("DB_PATH", "/app/db/events.db")


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def query(sql: str, params=()) -> list:
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def scalar(sql: str, params=(), default=0):
    with get_conn() as conn:
        row = conn.execute(sql, params).fetchone()
        if row:
            return row[0]
        return default


def db_exists() -> bool:
    return os.path.exists(DB_PATH)
