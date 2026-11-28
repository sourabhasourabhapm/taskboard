"""SQLite-backed task storage.

Cloud Run containers are stateless, so the default database lives in the
container and resets on each new revision. The backlog story "Persist tasks
in Firestore" swaps this out; the rest of the app only talks to TaskStore.
"""

from __future__ import annotations

import sqlite3
import threading
from datetime import UTC, datetime

VALID_STATUSES = ("todo", "in_progress", "done")


class TaskStore:
    def __init__(self, path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'todo',
                    created_at TEXT NOT NULL
                )
                """
            )
            self._conn.commit()

    def list(self, status: str | None = None) -> list[dict]:
        query = "SELECT * FROM tasks"
        params: tuple = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY id"
        with self._lock:
            rows = self._conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get(self, task_id: int) -> dict | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row) if row else None

    def create(self, title: str) -> dict:
        now = datetime.now(UTC).isoformat(timespec="seconds")
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO tasks (title, status, created_at) VALUES (?, 'todo', ?)",
                (title, now),
            )
            self._conn.commit()
            task_id = cur.lastrowid
        return self.get(task_id)  # type: ignore[arg-type,return-value]

    def update(
        self, task_id: int, title: str | None = None, status: str | None = None
    ) -> dict | None:
        if self.get(task_id) is None:
            return None
        fields, params = [], []
        if title is not None:
            fields.append("title = ?")
            params.append(title)
        if status is not None:
            fields.append("status = ?")
            params.append(status)
        if fields:
            params.append(task_id)
            with self._lock:
                self._conn.execute(f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?", params)
                self._conn.commit()
        return self.get(task_id)

    def delete(self, task_id: int) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            self._conn.commit()
        return cur.rowcount > 0
