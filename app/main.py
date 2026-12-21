import re
import sqlite3
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response, status
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, StrictBool, field_validator

from app import db

NOT_FOUND_DETAIL = "任务不存在"
WEB_DIR = Path(__file__).resolve().parent.parent / "web"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create the database file and table on every application start.
    db.init_db()
    yield


app = FastAPI(
    title="小步任务板",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    due_date: date | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not 1 <= len(value) <= 80:
            raise ValueError("标题去掉首尾空格后必须是 1–80 字")
        return value

    @field_validator("due_date", mode="before")
    @classmethod
    def validate_due_date(cls, value):
        if value is None:
            return None
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("截止日期必须是 YYYY-MM-DD 格式的字符串")
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("截止日期不是有效日期") from exc


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    done: StrictBool


class TaskOut(BaseModel):
    id: int
    title: str
    due_date: date | None
    done: bool
    created_at: datetime


def row_to_task(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "due_date": row["due_date"],
        "done": bool(row["done"]),
        "created_at": row["created_at"],
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/tasks", response_model=list[TaskOut])
def list_tasks():
    with db.connection() as conn:
        rows = conn.execute(
            "SELECT id, title, due_date, done, created_at "
            "FROM tasks ORDER BY created_at DESC, id DESC"
        ).fetchall()
    return [row_to_task(row) for row in rows]


@app.post(
    "/api/tasks",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
)
def create_task(payload: TaskCreate):
    due_date = payload.due_date.isoformat() if payload.due_date else None
    with db.connection() as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (title, due_date) VALUES (?, ?)",
            (payload.title, due_date),
        )
        row = conn.execute(
            "SELECT id, title, due_date, done, created_at FROM tasks WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return row_to_task(row)


@app.patch("/api/tasks/{id}", response_model=TaskOut)
def update_task(id: int, payload: TaskUpdate):
    task_id = id
    with db.connection() as conn:
        exists = conn.execute(
            "SELECT 1 FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if exists is None:
            raise HTTPException(status_code=404, detail=NOT_FOUND_DETAIL)

        conn.execute(
            "UPDATE tasks SET done = ? WHERE id = ?",
            (1 if payload.done else 0, task_id),
        )
        row = conn.execute(
            "SELECT id, title, due_date, done, created_at FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
    return row_to_task(row)


@app.delete("/api/tasks/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(id: int):
    with db.connection() as conn:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail=NOT_FOUND_DETAIL)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Keep the API routes above this mount: "/" serves the static page and assets.
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
