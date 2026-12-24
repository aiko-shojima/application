import hashlib
import sqlite3
from .decide import decide
from .models import Outcome


def connect(path=":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path, isolation_level=None)
    conn.execute("""CREATE TABLE IF NOT EXISTS results(
        file_hash TEXT PRIMARY KEY, issuer TEXT, invoice_number TEXT,
        outcome TEXT NOT NULL, extraction TEXT NOT NULL, version TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    return conn


def _saved(conn, file_hash):
    row = conn.execute("SELECT outcome FROM results WHERE file_hash=?", (file_hash,)).fetchone()
    return Outcome.model_validate_json(row[0]) if row else None


def is_processed(conn, issuer, invoice_number) -> bool:
    """過去に「一致」になった発行者と番号の組か。"""
    rows = conn.execute("SELECT outcome FROM results WHERE issuer=? AND invoice_number=?",
                        (issuer, invoice_number)).fetchall()
    return any(Outcome.model_validate_json(r[0]).judgment.value == "一致" for r in rows)


def process(conn, data: bytes, extract, requests, version: str) -> Outcome:
    file_hash = hashlib.sha256(data).hexdigest()
    if saved := _saved(conn, file_hash):
        return saved
    first, second = extract(data), extract(data)
    conn.execute("BEGIN IMMEDIATE")  # 重複確認と保存をまとめて行う
    try:
        if saved := _saved(conn, file_hash):
            conn.execute("COMMIT")
            return saved
        outcome = decide(first, second, requests, is_processed(conn, first.issuer, first.invoice_number))
        conn.execute("INSERT INTO results(file_hash,issuer,invoice_number,outcome,extraction,version) VALUES(?,?,?,?,?,?)",
                     (file_hash, first.issuer, first.invoice_number, outcome.model_dump_json(),
                      f"[{first.model_dump_json()},{second.model_dump_json()}]", version))
        conn.execute("COMMIT")
        return outcome
    except BaseException:
        conn.execute("ROLLBACK")
        raise
