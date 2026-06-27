import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from collections.abc import Iterator
from typing import Any


class ConversationStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    memory TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    structured_json TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, id)")

    def create_session(self, title: str = "未命名对话") -> str:
        session_id = uuid.uuid4().hex
        with self._connection() as conn:
            conn.execute(
                "INSERT INTO sessions(id, title) VALUES (?, ?)",
                (session_id, title[:40] or "未命名对话"),
            )
        return session_id

    def ensure_session(self, session_id: str | None, title: str) -> str:
        if not session_id:
            return self.create_session(title)
        with self._connection() as conn:
            row = conn.execute("SELECT id FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return session_id if row else self.create_session(title)

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        structured_json: str | None = None,
    ) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO messages(session_id, role, content, structured_json)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, role, content, structured_json),
            )
            conn.execute(
                "UPDATE sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (session_id,),
            )

    def get_messages(self, session_id: str, limit: int = 20) -> list[dict[str, Any]]:
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT role, content, structured_json, created_at
                FROM messages
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def list_sessions(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT s.id, s.title, s.memory, s.updated_at,
                       COALESCE((SELECT m.content FROM messages m WHERE m.session_id = s.id ORDER BY m.id DESC LIMIT 1), '') AS last_message,
                       COALESCE((SELECT MAX(m.id) FROM messages m WHERE m.session_id = s.id), 0) AS last_message_id
                FROM sessions s
                ORDER BY last_message_id DESC, s.updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_session(self, session_id: str) -> None:
        with self._connection() as conn:
            conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))

    def get_memory(self, session_id: str) -> str:
        with self._connection() as conn:
            row = conn.execute("SELECT memory FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return row["memory"] if row else ""

    def update_memory(self, session_id: str) -> str:
        messages = self.get_messages(session_id, limit=6)
        snippets = []
        for message in messages:
            content = message["content"].replace("\n", " ").strip()
            if content:
                snippets.append(f"{message['role']}: {content[:120]}")
        memory = " | ".join(snippets)[-1200:]
        with self._connection() as conn:
            conn.execute(
                "UPDATE sessions SET memory = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (memory, session_id),
            )
        return memory
