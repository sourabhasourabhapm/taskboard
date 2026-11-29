"""Task storage backends (SQLite for local/tests, Firestore for Cloud Run).

The rest of the app talks to TaskStoreProtocol so SQLite and Firestore share
the exact same interface.
"""

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import UTC, datetime
from typing import Any, Protocol

VALID_STATUSES = ("todo", "in_progress", "done")
UNSET: Any = object()


def _normalize_task(data: dict) -> dict:
    task = dict(data)
    task.setdefault("due_date", None)
    return task


def _sort_tasks(tasks: list[dict]) -> list[dict]:
    """Sort tasks with due dates first (earliest/overdue at top), then by id."""
    return sorted(
        tasks,
        key=lambda item: (
            item.get("due_date") is None,
            item.get("due_date") or "",
            item["id"],
        ),
    )


class TaskStoreProtocol(Protocol):
    def list(self, status: str | None = None) -> list[dict]: ...

    def get(self, task_id: int) -> dict | None: ...

    def create(self, title: str, due_date: str | None = None) -> dict: ...

    def update(
        self,
        task_id: int,
        title: str | None = None,
        status: str | None = None,
        due_date: Any = UNSET,
    ) -> dict | None: ...

    def delete(self, task_id: int) -> bool: ...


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
                    created_at TEXT NOT NULL,
                    due_date TEXT
                )
                """
            )
            cols = {
                row["name"] for row in self._conn.execute("PRAGMA table_info(tasks)").fetchall()
            }
            if "due_date" not in cols:
                self._conn.execute("ALTER TABLE tasks ADD COLUMN due_date TEXT")
            self._conn.commit()

    def list(self, status: str | None = None) -> list[dict]:
        query = "SELECT * FROM tasks"
        params: tuple = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        with self._lock:
            rows = self._conn.execute(query, params).fetchall()
        return _sort_tasks([_normalize_task(dict(r)) for r in rows])

    def get(self, task_id: int) -> dict | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return _normalize_task(dict(row)) if row else None

    def create(self, title: str, due_date: str | None = None) -> dict:
        now = datetime.now(UTC).isoformat(timespec="seconds")
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO tasks (title, status, created_at, due_date) VALUES (?, 'todo', ?, ?)",
                (title, now, due_date),
            )
            self._conn.commit()
            task_id = cur.lastrowid
        return self.get(task_id)  # type: ignore[arg-type,return-value]

    def update(
        self,
        task_id: int,
        title: str | None = None,
        status: str | None = None,
        due_date: Any = UNSET,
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
        if due_date is not UNSET:
            fields.append("due_date = ?")
            params.append(due_date)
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


class FirestoreTaskStore:
    """Google Cloud Firestore-backed task storage using monotonic integer IDs."""

    def __init__(
        self,
        collection_name: str = "tasks",
        meta_collection: str = "_meta",
        counter_doc: str = "tasks",
        client: Any | None = None,
    ) -> None:
        self._collection_name = collection_name
        self._meta_collection = meta_collection
        self._counter_doc = counter_doc
        self._client = client

    def _get_client(self) -> Any:
        if self._client is None:
            from google.cloud import firestore

            project = os.getenv("FIRESTORE_PROJECT") or os.getenv("GCP_PROJECT_ID") or None
            database = os.getenv("FIRESTORE_DATABASE") or "(default)"
            self._client = firestore.Client(project=project, database=database)
        return self._client

    def list(self, status: str | None = None) -> list[dict]:
        coll = self._get_client().collection(self._collection_name)
        if status:
            from google.cloud.firestore_v1.base_query import FieldFilter

            docs = coll.where(filter=FieldFilter("status", "==", status)).stream()
        else:
            docs = coll.stream()
        items = [_normalize_task(data) for snap in docs if (data := snap.to_dict()) is not None]
        return _sort_tasks(items)

    def get(self, task_id: int) -> dict | None:
        snap = self._get_client().collection(self._collection_name).document(str(task_id)).get()
        if not snap.exists:
            return None
        data = snap.to_dict()
        return _normalize_task(data) if data is not None else None

    def create(self, title: str, due_date: str | None = None) -> dict:
        from google.cloud import firestore

        client = self._get_client()
        counter_ref = client.collection(self._meta_collection).document(self._counter_doc)
        tasks_coll = client.collection(self._collection_name)
        now = datetime.now(UTC).isoformat(timespec="seconds")

        @firestore.transactional
        def _allocate_and_create(transaction: Any) -> dict:
            snap = counter_ref.get(transaction=transaction)
            last_id = (snap.to_dict() or {}).get("last_id", 0) if snap.exists else 0
            next_id = int(last_id) + 1
            task = {
                "id": next_id,
                "title": title,
                "status": "todo",
                "created_at": now,
                "due_date": due_date,
            }
            transaction.set(counter_ref, {"last_id": next_id})
            transaction.set(tasks_coll.document(str(next_id)), task)
            return task

        return _allocate_and_create(client.transaction())

    def update(
        self,
        task_id: int,
        title: str | None = None,
        status: str | None = None,
        due_date: Any = UNSET,
    ) -> dict | None:
        doc_ref = self._get_client().collection(self._collection_name).document(str(task_id))
        snap = doc_ref.get()
        if not snap.exists:
            return None
        updates: dict[str, Any] = {}
        if title is not None:
            updates["title"] = title
        if status is not None:
            updates["status"] = status
        if due_date is not UNSET:
            updates["due_date"] = due_date
        if updates:
            doc_ref.update(updates)
        task = _normalize_task(snap.to_dict() or {})
        task.update(updates)
        return task

    def delete(self, task_id: int) -> bool:
        doc_ref = self._get_client().collection(self._collection_name).document(str(task_id))
        snap = doc_ref.get()
        if not snap.exists:
            return False
        doc_ref.delete()
        return True


def create_store(db_path: str | None = None) -> TaskStoreProtocol:
    """Return SQLite TaskStore for local/tests or FirestoreTaskStore in prod."""
    if db_path is not None:
        return TaskStore(db_path)
    backend = os.getenv("STORAGE_BACKEND") or (
        "firestore" if os.getenv("APP_ENV") == "prod" else "sqlite"
    )
    if backend == "firestore":
        return FirestoreTaskStore()
    if backend == "sqlite":
        return TaskStore(os.getenv("DB_PATH", ":memory:"))
    raise ValueError(f"Unsupported STORAGE_BACKEND: {backend!r}")
