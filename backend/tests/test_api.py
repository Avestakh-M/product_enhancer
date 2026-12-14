import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import store
from app.main import app
from app.worker.celery_app import celery_app

client = TestClient(app)


class FakeTask:
    id = "task-123"


@pytest.fixture(autouse=True)
def fake_celery(monkeypatch):
    sent = []
    monkeypatch.setattr(celery_app, "send_task", lambda name, args=None, **kw: sent.append((name, args)) or FakeTask())
    return sent


def _png(size=(32, 32)):
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, "PNG")
    return buf.getvalue()


def test_upload_accepts_valid_image_and_queues_task(fake_celery):
    r = client.post("/api/upload", files={"file": ("x.png", _png(), "image/png")})
    assert r.status_code == 200 and r.json()["task_id"] == "task-123"
    assert fake_celery[0][0] == "process_image"
    assert store.task_known("task-123")


def test_upload_rejects_fake_image_even_with_image_mimetype():
    r = client.post("/api/upload", files={"file": ("x.png", b"not an image", "image/png")})
    assert r.status_code == 400


def test_upload_ignores_dangerous_filename(fake_celery):
    r = client.post("/api/upload", files={"file": ("../../etc/passwd.sh", _png(), "image/png")})
    assert r.status_code == 200
    assert fake_celery[0][1][0].endswith(".png")


def test_upload_rejects_oversized_file(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 0)
    r = client.post("/api/upload", files={"file": ("x.png", _png(), "image/png")})
    assert r.status_code == 413


def test_upload_rejects_unsupported_format():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buf, "GIF")
    r = client.post("/api/upload", files={"file": ("x.gif", buf.getvalue(), "image/gif")})
    assert r.status_code == 400


def test_status_unknown_task_is_404(monkeypatch):
    class Pending:
        state = "PENDING"
    monkeypatch.setattr(celery_app, "AsyncResult", lambda tid: Pending())
    assert client.get("/api/status/never-existed").status_code == 404


def test_status_success_hides_server_paths(monkeypatch):
    class Done:
        state = "SUCCESS"
        result = {"image_id": "abc", "output_path": "/data/outputs/abc_out.jpg", "report": {"qa": {}}}
    monkeypatch.setattr(celery_app, "AsyncResult", lambda tid: Done())
    body = client.get("/api/status/t").json()
    assert body["status"] == "success"
    assert "output_path" not in body["result"]


def test_review_endpoints_validate_action():
    assert client.post("/api/review/t1", json={"action": "delete"}).status_code == 422
    assert client.post("/api/review/missing", json={"action": "approve"}).status_code == 404
