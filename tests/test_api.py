import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(db_path=":memory:"))


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert "env" in data


def test_health_reports_staging_env(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("APP_VERSION", "abc123def456")
    staging_client = TestClient(create_app(db_path=":memory:"))
    res = staging_client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "version": "abc123def456", "env": "staging"}


def test_index_serves_ui(client):
    res = client.get("/")
    assert res.status_code == 200
    html = res.text
    assert "Taskboard" in html
    for status, heading in (
        ("todo", "To do"),
        ("in_progress", "In progress"),
        ("done", "Done"),
    ):
        assert f'data-status="{status}"' in html
        assert heading in html
    assert "Move back" in html and "Move forward" in html
    assert "@media (max-width: 720px)" in html
    assert "grid-template-columns:1fr" in html


def test_board_move_persists_across_reload(client):
    task_id = client.post("/api/tasks", json={"title": "Move me"}).json()["id"]
    for target_status in ("in_progress", "done", "in_progress"):
        res = client.patch(f"/api/tasks/{task_id}", json={"status": target_status})
        assert res.status_code == 200
        tasks = client.get("/api/tasks").json()
        assert tasks == [{**tasks[0], "status": target_status}]


def test_create_and_list(client):
    res = client.post("/api/tasks", json={"title": "  Write tests  "})
    assert res.status_code == 201
    task = res.json()
    assert task["title"] == "Write tests"
    assert task["status"] == "todo"
    assert client.get("/api/tasks").json() == [task]


@pytest.mark.parametrize("bad_title", ["", "   ", "\t\n", "a" * 201])
def test_create_rejects_invalid_title(client, bad_title):
    assert client.post("/api/tasks", json={"title": bad_title}).status_code == 422
    assert client.get("/api/tasks").json() == []


def test_get_task_by_id(client):
    created = client.post("/api/tasks", json={"title": "Read docs"}).json()
    res = client.get(f"/api/tasks/{created['id']}")
    assert res.status_code == 200
    assert res.json() == created


def test_update_title_and_rejects_blank_title(client):
    task_id = client.post("/api/tasks", json={"title": "Old title"}).json()["id"]
    res = client.patch(f"/api/tasks/{task_id}", json={"title": "  New title  "})
    assert res.status_code == 200
    assert res.json()["title"] == "New title"

    for bad_title in ("", "   "):
        assert client.patch(f"/api/tasks/{task_id}", json={"title": bad_title}).status_code == 422
    assert client.get(f"/api/tasks/{task_id}").json()["title"] == "New title"


def test_update_status(client):
    task_id = client.post("/api/tasks", json={"title": "Ship it"}).json()["id"]
    res = client.patch(f"/api/tasks/{task_id}", json={"status": "in_progress"})
    assert res.status_code == 200
    assert res.json()["status"] == "in_progress"


def test_update_rejects_bad_status(client):
    task_id = client.post("/api/tasks", json={"title": "x"}).json()["id"]
    res = client.patch(f"/api/tasks/{task_id}", json={"status": "blocked"})
    assert res.status_code == 422


def test_filter_by_status(client):
    todo_id = client.post("/api/tasks", json={"title": "todo task"}).json()["id"]
    prog_id = client.post("/api/tasks", json={"title": "in progress task"}).json()["id"]
    done_id = client.post("/api/tasks", json={"title": "done task"}).json()["id"]
    client.patch(f"/api/tasks/{prog_id}", json={"status": "in_progress"})
    client.patch(f"/api/tasks/{done_id}", json={"status": "done"})

    assert [t["id"] for t in client.get("/api/tasks").json()] == [todo_id, prog_id, done_id]
    assert [t["id"] for t in client.get("/api/tasks", params={"status": "todo"}).json()] == [
        todo_id
    ]
    assert [t["id"] for t in client.get("/api/tasks", params={"status": "in_progress"}).json()] == [
        prog_id
    ]
    assert [t["id"] for t in client.get("/api/tasks", params={"status": "done"}).json()] == [
        done_id
    ]


def test_filter_by_status_empty_and_invalid(client):
    client.post("/api/tasks", json={"title": "only todo"})
    res_empty = client.get("/api/tasks", params={"status": "done"})
    assert res_empty.status_code == 200
    assert res_empty.json() == []

    for bad_status in ("blocked", ""):
        assert client.get("/api/tasks", params={"status": bad_status}).status_code == 422


def test_delete(client):
    task_id = client.post("/api/tasks", json={"title": "temp"}).json()["id"]
    assert client.delete(f"/api/tasks/{task_id}").status_code == 204
    assert client.get(f"/api/tasks/{task_id}").status_code == 404


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_missing_task_returns_404(client, method):
    kwargs = {"json": {"title": "x"}} if method == "patch" else {}
    assert getattr(client, method)("/api/tasks/999", **kwargs).status_code == 404
