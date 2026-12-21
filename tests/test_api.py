import pytest
from fastapi.testclient import TestClient

from app.main import app


def create_task(client, title="交水费", due_date="2026-12-20"):
    payload = {"title": title}
    if due_date is not None:
        payload["due_date"] = due_date
    return client.post("/api/tasks", json=payload)


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_empty_list(client):
    response = client.get("/api/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_create_task_trims_title_and_returns_contract_fields(client):
    response = create_task(client, title="  交水费  ")

    assert response.status_code == 201
    task = response.json()
    assert task["title"] == "交水费"
    assert task["due_date"] == "2026-12-20"
    assert task["done"] is False
    assert isinstance(task["id"], int)
    assert isinstance(task["created_at"], str)
    assert task["created_at"]

    listed = client.get("/api/tasks")
    assert listed.status_code == 200
    assert listed.json() == [task]


def test_create_without_due_date(client):
    response = client.post("/api/tasks", json={"title": "买牛奶"})
    assert response.status_code == 201
    assert response.json()["due_date"] is None


@pytest.mark.parametrize("title", ["", "   "])
def test_create_rejects_blank_title(client, title):
    response = client.post("/api/tasks", json={"title": title})
    assert response.status_code == 422
    assert client.get("/api/tasks").json() == []


def test_create_accepts_80_characters(client):
    response = client.post("/api/tasks", json={"title": "a" * 80})
    assert response.status_code == 201
    assert len(response.json()["title"]) == 80


def test_create_rejects_81_characters(client):
    response = client.post("/api/tasks", json={"title": "a" * 81})
    assert response.status_code == 422
    assert client.get("/api/tasks").json() == []


@pytest.mark.parametrize("due_date", ["2026-02-31", "12/20/2026", ""])
def test_create_rejects_invalid_due_date(client, due_date):
    response = client.post(
        "/api/tasks",
        json={"title": "交水费", "due_date": due_date},
    )
    assert response.status_code == 422
    assert client.get("/api/tasks").json() == []


def test_create_rejects_extra_fields(client):
    response = client.post(
        "/api/tasks",
        json={"title": "交水费", "done": True},
    )
    assert response.status_code == 422
    assert client.get("/api/tasks").json() == []


def test_list_orders_newest_first(client):
    first = create_task(client, title="第一件事").json()
    second = create_task(client, title="第二件事").json()

    tasks = client.get("/api/tasks").json()
    assert [task["id"] for task in tasks] == [second["id"], first["id"]]


def test_toggle_done_is_idempotent(client):
    task = create_task(client).json()
    task_id = task["id"]

    done = client.patch(f"/api/tasks/{task_id}", json={"done": True})
    assert done.status_code == 200
    assert done.json()["done"] is True

    done_again = client.patch(f"/api/tasks/{task_id}", json={"done": True})
    assert done_again.status_code == 200
    assert done_again.json()["done"] is True

    reopened = client.patch(f"/api/tasks/{task_id}", json={"done": False})
    assert reopened.status_code == 200
    assert reopened.json()["done"] is False


def test_patch_requires_only_done(client):
    task = create_task(client).json()
    task_id = task["id"]

    with_title = client.patch(
        f"/api/tasks/{task_id}",
        json={"done": True, "title": "偷偷改标题"},
    )
    assert with_title.status_code == 422

    missing_done = client.patch(f"/api/tasks/{task_id}", json={})
    assert missing_done.status_code == 422


def test_patch_unknown_id_returns_404(client):
    response = client.patch("/api/tasks/999999", json={"done": True})
    assert response.status_code == 404
    assert response.json() == {"detail": "任务不存在"}


def test_delete_task(client):
    task = create_task(client).json()
    task_id = task["id"]

    deleted = client.delete(f"/api/tasks/{task_id}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get("/api/tasks").json() == []

    missing = client.delete(f"/api/tasks/{task_id}")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "任务不存在"}


def test_database_persists_between_app_starts(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "persist.db"))

    with TestClient(app) as first_client:
        created = create_task(first_client, title="重启后还在").json()

    with TestClient(app) as second_client:
        tasks = second_client.get("/api/tasks").json()
        assert [task["id"] for task in tasks] == [created["id"]]
        assert tasks[0]["title"] == "重启后还在"


def test_sql_injection_title_is_stored_as_text(client):
    evil_title = "'); DROP TABLE tasks; --"
    created = create_task(client, title=evil_title)
    assert created.status_code == 201
    assert created.json()["title"] == evil_title

    # The table must still exist and accept new rows.
    second = create_task(client, title="表还在")
    assert second.status_code == 201
    assert len(client.get("/api/tasks").json()) == 2


@pytest.mark.parametrize(
    "due_date",
    [
        "2026-12-20T00:00:00",
        0,
        "1766188800",
        True,
    ],
)
def test_create_rejects_non_date_due_date_values(client, due_date):
    response = client.post(
        "/api/tasks",
        json={"title": "严格日期测试", "due_date": due_date},
    )
    assert response.status_code == 422
    assert client.get("/api/tasks").json() == []


def test_create_rejects_numeric_title(client):
    response = client.post("/api/tasks", json={"title": 123})
    assert response.status_code == 422
    assert client.get("/api/tasks").json() == []


@pytest.mark.parametrize("done", [1, 0, "true", "false", None])
def test_patch_requires_strict_boolean_done(client, done):
    task = create_task(client).json()
    response = client.patch(f"/api/tasks/{task['id']}", json={"done": done})
    assert response.status_code == 422
    assert client.get("/api/tasks").json()[0]["done"] is False
