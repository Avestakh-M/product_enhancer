from app.pipeline import review_store as rs


def test_queue_roundtrip_is_shared_through_redis():
    rs.enqueue_for_review("t1", {"task_id": "t1", "reviewed": False})
    rs.enqueue_for_review("t2", {"task_id": "t2", "reviewed": False})
    assert {i["task_id"] for i in rs.list_queue()} == {"t1", "t2"}

    assert rs.submit_action("t1", "approve") is True
    assert [i["task_id"] for i in rs.list_queue()] == ["t2"]
    assert rs.submit_action("missing", "approve") is False
