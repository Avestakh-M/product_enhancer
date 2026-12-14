import cv2
import numpy as np
import pytest

from app.errors import InvalidImageError
from app.pipeline import orchestrator as orch
from app.pipeline import review_store


def _photo(tmp_path):
    img = np.full((400, 600, 3), (60, 90, 120), np.uint8)       # پس‌زمینه‌ی تیره
    img[120:300, 200:380] = (30, 140, 220)                       # «محصول»
    p = tmp_path / "in.jpg"
    cv2.imwrite(str(p), img)
    return str(p)


def _fake_segment(img):
    m = np.zeros(img.shape[:2], np.uint8)
    h, w = m.shape
    m[int(h * .3):int(h * .75), int(w * .33):int(w * .63)] = 255
    return m


def test_pipeline_outputs_square_white_canvas_and_queues_bad_qa(tmp_path, monkeypatch):
    monkeypatch.setattr(orch, "segment_product", _fake_segment)
    monkeypatch.setattr(orch, "compute_qa", lambda p: {"brisque": 99, "niqe": 9, "passed": False, "decision": "send_to_review"})
    out = tmp_path / "out.jpg"
    report = orch.run_pipeline(_photo(tmp_path), str(out), "img1", "task1")

    res = cv2.imread(str(out))
    assert res.shape[:2] == (1000, 1000)
    assert res[5, 5].tolist() == [255, 255, 255]
    assert report["segmented"] is True
    assert [i["task_id"] for i in review_store.list_queue()] == ["task1"]


def test_pipeline_falls_back_when_nothing_detected(tmp_path, monkeypatch):
    monkeypatch.setattr(orch, "segment_product", lambda img: np.zeros(img.shape[:2], np.uint8))
    monkeypatch.setattr(orch, "compute_qa", lambda p: {"passed": True, "decision": "auto_accept"})
    out = tmp_path / "out.jpg"
    report = orch.run_pipeline(_photo(tmp_path), str(out), "img2", "task2")
    assert report["segmented"] is False and cv2.imread(str(out)).shape[:2] == (1000, 1000)
    assert review_store.list_queue() == []


def test_qa_crash_sends_to_human_review(tmp_path, monkeypatch):
    monkeypatch.setattr(orch, "segment_product", _fake_segment)
    def boom(p): raise RuntimeError("no weights")
    monkeypatch.setattr(orch, "compute_qa", boom)
    report = orch.run_pipeline(_photo(tmp_path), str(tmp_path / "o.jpg"), "img3", "task3")
    assert report["qa"]["decision"] == "send_to_review"
    assert len(review_store.list_queue()) == 1


def test_unreadable_image_raises_non_retryable_error(tmp_path):
    bad = tmp_path / "bad.jpg"
    bad.write_bytes(b"garbage")
    with pytest.raises(InvalidImageError):
        orch.run_pipeline(str(bad), str(tmp_path / "o.jpg"), "x", "t")
