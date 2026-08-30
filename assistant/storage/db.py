import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "assistant.db"
DEFAULT_SESSION_TITLE = "New chat"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS chat_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL DEFAULT 'New chat',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL DEFAULT 0,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    due_at TEXT NOT NULL,
    fired INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
"""


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _migrate_conversations_table(conn: sqlite3.Connection) -> None:
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(conversations)")}
    if "session_id" in columns:
        return

    conn.execute("ALTER TABLE conversations ADD COLUMN session_id INTEGER NOT NULL DEFAULT 0")

    has_legacy_messages = conn.execute(
        "SELECT 1 FROM conversations WHERE session_id = 0 LIMIT 1"
    ).fetchone()
    if has_legacy_messages:
        now = datetime.now().isoformat()
        cur = conn.execute(
            "INSERT INTO chat_sessions (title, created_at, updated_at) VALUES (?, ?, ?)",
            ("Earlier conversation", now, now),
        )
        conn.execute(
            "UPDATE conversations SET session_id = ? WHERE session_id = 0", (cur.lastrowid,)
        )


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(_SCHEMA)
        _migrate_conversations_table(conn)
        conn.commit()
    finally:
        conn.close()


def create_session(title: str = DEFAULT_SESSION_TITLE) -> int:
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        cur = conn.execute(
            "INSERT INTO chat_sessions (title, created_at, updated_at) VALUES (?, ?, ?)",
            (title, now, now),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_sessions() -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, title, created_at, updated_at FROM chat_sessions ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_latest_session_id() -> int | None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id FROM chat_sessions ORDER BY updated_at DESC LIMIT 1"
        ).fetchone()
        return row["id"] if row else None
    finally:
        conn.close()


def get_session_title(session_id: int) -> str | None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT title FROM chat_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return row["title"] if row else None
    finally:
        conn.close()


def rename_session(session_id: int, title: str) -> None:
    conn = get_connection()
    try:
        conn.execute("UPDATE chat_sessions SET title = ? WHERE id = ?", (title, session_id))
        conn.commit()
    finally:
        conn.close()


def delete_session(session_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
        conn.commit()
    finally:
        conn.close()


def _touch_session(conn: sqlite3.Connection, session_id: int) -> None:
    conn.execute(
        "UPDATE chat_sessions SET updated_at = ? WHERE id = ?",
        (datetime.now().isoformat(), session_id),
    )


def add_message(session_id: int, role: str, content: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO conversations (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (session_id, role, content, datetime.now().isoformat()),
        )
        _touch_session(conn, session_id)
        conn.commit()
    finally:
        conn.close()


def get_session_messages(session_id: int, limit: int | None = None) -> list[dict]:
    conn = get_connection()
    try:
        query = "SELECT role, content FROM conversations WHERE session_id = ? ORDER BY id ASC"
        params: tuple = (session_id,)
        if limit is not None:
            query = (
                "SELECT role, content FROM conversations WHERE session_id = ? "
                "ORDER BY id DESC LIMIT ?"
            )
            params = (session_id, limit)
        rows = conn.execute(query, params).fetchall()
        messages = [{"role": r["role"], "content": r["content"]} for r in rows]
        return list(reversed(messages)) if limit is not None else messages
    finally:
        conn.close()


def add_note(content: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO notes (content, created_at) VALUES (?, ?)",
            (content, datetime.now().isoformat()),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_notes() -> list[str]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT content FROM notes ORDER BY id ASC").fetchall()
        return [r["content"] for r in rows]
    finally:
        conn.close()


def search_notes(query: str) -> list[str]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT content FROM notes WHERE content LIKE ? ORDER BY id DESC",
            (f"%{query}%",),
        ).fetchall()
        return [r["content"] for r in rows]
    finally:
        conn.close()


def add_reminder(text: str, due_at: datetime) -> int:
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO reminders (text, due_at, fired, created_at) VALUES (?, ?, 0, ?)",
            (text, due_at.isoformat(), datetime.now().isoformat()),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_pending_reminders() -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, text, due_at FROM reminders WHERE fired = 0 ORDER BY due_at ASC"
        ).fetchall()
        return [{"id": r["id"], "text": r["text"], "due_at": r["due_at"]} for r in rows]
    finally:
        conn.close()


def mark_reminder_fired(reminder_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("UPDATE reminders SET fired = 1 WHERE id = ?", (reminder_id,))
        conn.commit()
    finally:
        conn.close()
