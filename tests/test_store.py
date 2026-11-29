from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.store import FirestoreTaskStore, TaskStore, create_store


class _FakeSnapshot:
    def __init__(self, doc_id: str, data: dict[str, Any] | None) -> None:
        self.id = doc_id
        self._data = deepcopy(data) if data is not None else None

    @property
    def exists(self) -> bool:
        return self._data is not None

    def to_dict(self) -> dict[str, Any] | None:
        return deepcopy(self._data) if self._data is not None else None


class _FakeDocumentRef:
    def __init__(self, store: dict[str, dict[str, Any]], doc_id: str) -> None:
        self._store = store
        self.id = doc_id

    def get(self, transaction: Any = None) -> _FakeSnapshot:
        return _FakeSnapshot(self.id, self._store.get(self.id))

    def set(self, data: dict[str, Any]) -> None:
        self._store[self.id] = deepcopy(data)

    def update(self, updates: dict[str, Any]) -> None:
        self._store[self.id].update(deepcopy(updates))

    def delete(self) -> None:
        self._store.pop(self.id, None)


class _FakeQuery:
    def __init__(self, store: dict[str, dict[str, Any]], field: str, value: Any) -> None:
        self._store = store
        self._field = field
        self._value = value

    def stream(self) -> list[_FakeSnapshot]:
        return [
            _FakeSnapshot(doc_id, data)
            for doc_id, data in self._store.items()
            if data.get(self._field) == self._value
        ]


class _FakeCollection:
    def __init__(self, store: dict[str, dict[str, Any]]) -> None:
        self._store = store

    def document(self, doc_id: str) -> _FakeDocumentRef:
        return _FakeDocumentRef(self._store, doc_id)

    def where(self, *, filter: Any) -> _FakeQuery:
        return _FakeQuery(self._store, filter.field_path, filter.value)

    def stream(self) -> list[_FakeSnapshot]:
        # Reverse order intentionally so tests verify sorting by integer id.
        return [_FakeSnapshot(doc_id, data) for doc_id, data in reversed(list(self._store.items()))]


class _FakeTransaction:
    def __init__(self) -> None:
        self._ops: list[tuple[str, _FakeDocumentRef, dict[str, Any]]] = []
        self._max_attempts = 5
        self._id: bytes | None = b"fake-tx"
        self._read_only = False

    def _begin(self, retry_id: Any = None) -> None:
        self._ops.clear()

    def set(self, ref: _FakeDocumentRef, data: dict[str, Any]) -> None:
        self._ops.append(("set", ref, deepcopy(data)))

    def _commit(self) -> list[Any]:
        for op, ref, data in self._ops:
            if op == "set":
                ref.set(data)
        self._ops.clear()
        return []

    def _rollback(self) -> None:
        self._ops.clear()

    def _clean_up(self) -> None:
        self._ops.clear()


class _FakeFirestoreClient:
    def __init__(self) -> None:
        self.collections: dict[str, dict[str, dict[str, Any]]] = {}

    def collection(self, name: str) -> _FakeCollection:
        return _FakeCollection(self.collections.setdefault(name, {}))

    def transaction(self) -> _FakeTransaction:
        return _FakeTransaction()


def test_firestore_store_crud_and_persistence_across_restarts():
    client = _FakeFirestoreClient()
    store = FirestoreTaskStore(client=client)

    t1 = store.create("First task")
    t2 = store.create("Second task")
    assert t1["id"] == 1
    assert t1["status"] == "todo"
    assert t2["id"] == 2

    # Simulate a Cloud Run revision restart with a brand new store instance.
    restarted_store = FirestoreTaskStore(client=client)
    assert [t["id"] for t in restarted_store.list()] == [1, 2]
    assert restarted_store.get(1) == t1
    assert restarted_store.get(999) is None

    updated = restarted_store.update(1, title="Updated", status="done")
    assert updated == {**t1, "title": "Updated", "status": "done"}
    assert restarted_store.update(999, title="Missing") is None

    assert [t["id"] for t in restarted_store.list(status="done")] == [1]
    assert [t["id"] for t in restarted_store.list(status="todo")] == [2]

    assert restarted_store.delete(1) is True
    assert restarted_store.delete(1) is False
    assert restarted_store.get(1) is None

    t3 = restarted_store.create("Third task")
    assert t3["id"] == 3


def test_api_works_with_firestore_store():
    client = _FakeFirestoreClient()
    api_client = TestClient(create_app(store=FirestoreTaskStore(client=client)))

    created = api_client.post("/api/tasks", json={"title": "  Persist me  "}).json()
    assert created["id"] == 1
    assert created["title"] == "Persist me"

    patched = api_client.patch("/api/tasks/1", json={"status": "in_progress"}).json()
    assert patched["status"] == "in_progress"
    assert api_client.get("/api/tasks", params={"status": "in_progress"}).json() == [patched]

    assert api_client.delete("/api/tasks/1").status_code == 204
    assert api_client.get("/api/tasks/1").status_code == 404


def test_create_store_selects_backend(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("STORAGE_BACKEND", raising=False)
    assert isinstance(create_store(":memory:"), TaskStore)
    assert isinstance(create_store(), TaskStore)

    monkeypatch.setenv("APP_ENV", "staging")
    assert isinstance(create_store(), TaskStore)

    monkeypatch.setenv("APP_ENV", "prod")
    prod_store = create_store()
    assert isinstance(prod_store, FirestoreTaskStore)
    assert prod_store._client is None

    monkeypatch.setenv("STORAGE_BACKEND", "sqlite")
    assert isinstance(create_store(), TaskStore)

    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("STORAGE_BACKEND", "firestore")
    assert isinstance(create_store(), FirestoreTaskStore)

    monkeypatch.setenv("STORAGE_BACKEND", "invalid")
    with pytest.raises(ValueError, match="Unsupported STORAGE_BACKEND"):
        create_store()


def test_firestore_store_due_date_sorting_and_legacy_docs():
    client = _FakeFirestoreClient()
    # Seed a legacy document created before due_date existed.
    client.collections["tasks"] = {
        "1": {
            "id": 1,
            "title": "Legacy",
            "status": "todo",
            "created_at": "2026-11-28T00:00:00+00:00",
        }
    }
    client.collections["_meta"] = {"tasks": {"last_id": 1}}
    store = FirestoreTaskStore(client=client)

    later = store.create("Later", due_date="2099-05-01")
    overdue = store.create("Overdue", due_date="2020-01-15")
    assert [t["id"] for t in store.list()] == [overdue["id"], later["id"], 1]
    assert store.get(1)["due_date"] is None

    cleared = store.update(overdue["id"], due_date=None)
    assert cleared is not None and cleared["due_date"] is None
    assert [t["id"] for t in store.list()] == [later["id"], 1, overdue["id"]]


def test_sqlite_migrates_existing_table_without_due_date(tmp_path):
    import sqlite3

    db_file = tmp_path / "legacy.db"
    conn = sqlite3.connect(db_file)
    conn.execute(
        "CREATE TABLE tasks ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "title TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO tasks (title, status, created_at) "
        "VALUES ('Old', 'todo', '2026-11-28T00:00:00+00:00')"
    )
    conn.commit()
    conn.close()

    store = TaskStore(str(db_file))
    created = store.create("New", due_date="2020-01-01")
    assert [t["title"] for t in store.list()] == ["New", "Old"]
    assert created["due_date"] == "2020-01-01"
