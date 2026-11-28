"""HTTP API and web UI for Taskboard."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator

from app import __version__
from app.store import TaskStoreProtocol, create_store

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("taskboard")

STATIC_DIR = Path(__file__).parent / "static"
Status = Literal["todo", "in_progress", "done"]


def init_sentry() -> bool:
    """Turn on Sentry error tracking when SENTRY_DSN is set (optional)."""
    dsn = os.getenv("SENTRY_DSN", "").strip()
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


def _strip_title(value: object) -> object:
    """Strip surrounding whitespace so blank titles fail min_length validation."""
    return value.strip() if isinstance(value, str) else value


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)

    _normalize_title = field_validator("title", mode="before")(_strip_title)


class TaskPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    status: Status | None = None

    _normalize_title = field_validator("title", mode="before")(_strip_title)


class Task(BaseModel):
    id: int
    title: str
    status: Status
    created_at: str


def create_app(db_path: str | None = None, store: TaskStoreProtocol | None = None) -> FastAPI:
    init_sentry()
    active_store = store or create_store(db_path)
    app = FastAPI(title="Taskboard", version=__version__)

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "version": os.getenv("APP_VERSION", __version__),
            "env": os.getenv("APP_ENV", "dev"),
        }

    @app.get("/api/tasks", response_model=list[Task])
    def list_tasks(status: Status | None = None) -> list[dict]:
        return active_store.list(status)

    @app.post("/api/tasks", response_model=Task, status_code=201)
    def create_task(body: TaskIn) -> dict:
        return active_store.create(body.title)

    @app.get("/api/tasks/{task_id}", response_model=Task)
    def get_task(task_id: int) -> dict:
        task = active_store.get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.patch("/api/tasks/{task_id}", response_model=Task)
    def update_task(task_id: int, body: TaskPatch) -> dict:
        task = active_store.update(task_id, title=body.title, status=body.status)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.delete("/api/tasks/{task_id}", status_code=204)
    def delete_task(task_id: int) -> Response:
        if not active_store.delete(task_id):
            raise HTTPException(status_code=404, detail="Task not found")
        return Response(status_code=204)

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()
