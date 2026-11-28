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


def test_index_serves_ui(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "Taskboard" in res.text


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
    a = client.post("/api/tasks", json={"title": "a"}).json()["id"]
    client.post("/api/tasks", json={"title": "b"})
    client.patch(f"/api/tasks/{a}", json={"status": "done"})
    done = client.get("/api/tasks", params={"status": "done"}).json()
    assert [t["id"] for t in done] == [a]


def test_delete(client):
    task_id = client.post("/api/tasks", json={"title": "temp"}).json()["id"]
    assert client.delete(f"/api/tasks/{task_id}").status_code == 204
    assert client.get(f"/api/tasks/{task_id}").status_code == 404


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_missing_task_returns_404(client, method):
    kwargs = {"json": {"title": "x"}} if method == "patch" else {}
    assert getattr(client, method)("/api/tasks/999", **kwargs).status_code == 404
