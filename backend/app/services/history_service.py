"""SQLite CRUD and search service for conversations and messages."""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from app.database import get_connection


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class HistoryService:
    """Manages local conversation history in SQLite."""

    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path

    def create_conversation(self, title: str = "New Chat") -> dict:
        conv_id = str(uuid4())
        now = _utc_now()
        clean_title = title.strip() or "New Chat"

        with get_connection(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO conversations (id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (conv_id, clean_title, now, now),
            )
        return {
            "id": conv_id,
            "title": clean_title,
            "created_at": now,
            "updated_at": now,
            "message_count": 0,
        }

    def list_conversations(self, search: str | None = None) -> list[dict]:
        query = (search or "").strip()
        with get_connection(self._db_path) as conn:
            if query:
                pattern = f"%{query}%"
                rows = conn.execute(
                    """
                    SELECT
                        c.id,
                        c.title,
                        c.created_at,
                        c.updated_at,
                        (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count
                    FROM conversations c
                    WHERE c.title LIKE ?
                       OR EXISTS (
                           SELECT 1 FROM messages m
                           WHERE m.conversation_id = c.id
                             AND m.content LIKE ?
                       )
                    ORDER BY c.updated_at DESC
                    """,
                    (pattern, pattern),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT
                        c.id,
                        c.title,
                        c.created_at,
                        c.updated_at,
                        (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count
                    FROM conversations c
                    ORDER BY c.updated_at DESC
                    """
                ).fetchall()

        return [dict(row) for row in rows]

    def get_conversation(self, conversation_id: str) -> dict | None:
        with get_connection(self._db_path) as conn:
            conv = conn.execute(
                "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if conv is None:
                return None

            messages = conn.execute(
                """
                SELECT id, conversation_id, role, content, model, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC, rowid ASC
                """,
                (conversation_id,),
            ).fetchall()

        result = dict(conv)
        result["messages"] = [dict(m) for m in messages]
        return result

    def rename_conversation(self, conversation_id: str, title: str) -> dict | None:
        clean_title = title.strip()
        if not clean_title:
            return None
        now = _utc_now()
        with get_connection(self._db_path) as conn:
            cursor = conn.execute(
                """
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ?
                """,
                (clean_title, now, conversation_id),
            )
            if cursor.rowcount == 0:
                return None
            row = conn.execute(
                """
                SELECT
                    c.id,
                    c.title,
                    c.created_at,
                    c.updated_at,
                    (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count
                FROM conversations c
                WHERE c.id = ?
                """,
                (conversation_id,),
            ).fetchone()
        return dict(row) if row else None

    def delete_conversation(self, conversation_id: str) -> bool:
        with get_connection(self._db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )
            return cursor.rowcount > 0

    def clear_all_conversations(self) -> int:
        with get_connection(self._db_path) as conn:
            cursor = conn.execute("DELETE FROM conversations")
            return cursor.rowcount

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        model: str | None = None,
    ) -> dict:
        msg_id = str(uuid4())
        now = _utc_now()
        with get_connection(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO messages (id, conversation_id, role, content, model, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (msg_id, conversation_id, role, content, model, now),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
        return {
            "id": msg_id,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "model": model,
            "created_at": now,
        }

    def auto_title_if_default(self, conversation_id: str, first_prompt: str) -> None:
        trimmed = first_prompt.strip().replace("\n", " ")
        title = trimmed[:40] + ("..." if len(trimmed) > 40 else "")
        if not title:
            return
        with get_connection(self._db_path) as conn:
            conn.execute(
                """
                UPDATE conversations
                SET title = ?
                WHERE id = ? AND title = 'New Chat'
                """,
                (title, conversation_id),
            )

    def delete_last_assistant_message(self, conversation_id: str) -> bool:
        with get_connection(self._db_path) as conn:
            row = conn.execute(
                """
                SELECT id FROM messages
                WHERE conversation_id = ? AND role = 'assistant'
                ORDER BY created_at DESC, rowid DESC
                LIMIT 1
                """,
                (conversation_id,),
            ).fetchone()
            if row is None:
                return False
            conn.execute("DELETE FROM messages WHERE id = ?", (row["id"],))
            return True
