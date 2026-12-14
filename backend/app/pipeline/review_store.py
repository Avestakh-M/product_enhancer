"""صف بازبینی در Redis؛ بین پردازش API و worker مشترک است."""
import json
from typing import List

from app import store

QUEUE_KEY = "review:queue"


def enqueue_for_review(task_id: str, payload: dict) -> None:
    store.get_redis().hset(QUEUE_KEY, task_id, json.dumps(payload))


def list_queue() -> List[dict]:
    items = (json.loads(v) for v in store.get_redis().hvals(QUEUE_KEY))
    return [item for item in items if not item.get("reviewed")]


def submit_action(task_id: str, action: str) -> bool:
    r = store.get_redis()
    raw = r.hget(QUEUE_KEY, task_id)
    if raw is None:
        return False
    payload = json.loads(raw)
    payload["review_action"] = action
    payload["reviewed"] = True
    r.hset(QUEUE_KEY, task_id, json.dumps(payload))
    return True
