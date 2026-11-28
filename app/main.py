"""HTTP API and web UI for Taskboard."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app import __version__
from app.store import TaskStore

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("taskboard")

STATIC_DIR = Path(__file__).parent / "static"
Status = Literal["todo", "in_progress", "done"]


def init_sentry() -> bool:
    """Turn on Sentry error tracking when SENTRY_DSN is set (optional)."""
    dsn = os.getenv("SENTRY_DSN")
    if not dsn:
        return False
    try:
        import sentry_sdk
    except ImportError:
        log.warning("SENTRY_DSN is set but sentry-sdk is not installed")
        return False
    sentry_sdk.init(
        dsn=dsn,
        release=os.getenv("APP_VERSION", __version__),
        environment=os.getenv("APP_ENV", "dev"),
        traces_sample_rate=0.1,
    )
    return True


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class TaskPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    status: Status | None = None


class Task(BaseModel):
    id: int
    title: str
    status: Status
    created_at: str


def create_app(db_path: str | None = None) -> FastAPI:
    init_sentry()
    store = TaskStore(db_path or os.getenv("DB_PATH", ":memory:"))
    app = FastAPI(title="Taskboard", version=__version__)

    @app.get("/healthz")
    def healthz() -> dict:
        return {
            "status": "ok",
            "version": os.getenv("APP_VERSION", __version__),
            "env": os.getenv("APP_ENV", "dev"),
        }

    @app.get("/api/tasks", response_model=list[Task])
    def list_tasks(status: Status | None = None) -> list[dict]:
        return store.list(status)

    @app.post("/api/tasks", response_model=Task, status_code=201)
    def create_task(body: TaskIn) -> dict:
        return store.create(body.title.strip())

    @app.get("/api/tasks/{task_id}", response_model=Task)
    def get_task(task_id: int) -> dict:
        task = store.get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.patch("/api/tasks/{task_id}", response_model=Task)
    def update_task(task_id: int, body: TaskPatch) -> dict:
        title = body.title.strip() if body.title else None
        task = store.update(task_id, title=title, status=body.status)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.delete("/api/tasks/{task_id}", status_code=204)
    def delete_task(task_id: int) -> Response:
        if not store.delete(task_id):
            raise HTTPException(status_code=404, detail="Task not found")
        return Response(status_code=204)

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()
