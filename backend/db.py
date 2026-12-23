"""SQLite storage for tickets and audit log. Stdlib only — no ORM, no server."""

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = os.environ.get("DB_PATH", "build/trustdesk.db")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    question    TEXT NOT NULL,      -- PII already masked before insert
    reason      TEXT NOT NULL,
    confidence  TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    resolved    INTEGER NOT NULL DEFAULT 0,
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at   TEXT NOT NULL,
    question     TEXT NOT NULL,     -- PII masked
    answer       TEXT NOT NULL,
    confidence   TEXT NOT NULL,
    sources_json TEXT NOT NULL,
    ticket_id    INTEGER,
    blocked_action TEXT,
    elapsed_ms   INTEGER
);
"""


def _connect() -> sqlite3.Connection:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.executescript(_SCHEMA)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_ticket(question: str, reason: str, confidence: str) -> int:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO tickets (question, reason, confidence, created_at) "
            "VALUES (?, ?, ?, ?)",
            (question, reason, confidence, _now()),
        )
        return cur.lastrowid


def list_tickets(only_open: bool = False) -> list[dict]:
    q = (
        "SELECT * FROM tickets WHERE resolved = 0 ORDER BY id DESC"
        if only_open
        else "SELECT * FROM tickets ORDER BY id DESC"
    )
    with _connect() as conn:
        rows = conn.execute(q).fetchall()
    return [dict(r) for r in rows]


def resolve_ticket(ticket_id: int) -> bool:
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE tickets SET resolved = 1, resolved_at = ? "
            "WHERE id = ? AND resolved = 0",
            (_now(), ticket_id),
        )
        return cur.rowcount > 0


def log_audit(
    question: str,
    answer: str,
    confidence: str,
    sources: list[dict],
    ticket_id: int | None,
    blocked_action: str | None,
    elapsed_ms: int,
) -> None:
    import json

    with _connect() as conn:
        conn.execute(
            "INSERT INTO audit_log "
            "(created_at, question, answer, confidence, sources_json, "
            " ticket_id, blocked_action, elapsed_ms) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                _now(),
                question,
                answer,
                confidence,
                json.dumps(sources),
                ticket_id,
                blocked_action,
                elapsed_ms,
            ),
        )
