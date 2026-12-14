"""دسترسی مشترک به Redis برای API و worker."""
from functools import lru_cache

import redis

from app.config import settings

TASK_TTL = settings.FILE_TTL_HOURS * 3600


@lru_cache(maxsize=1)
def get_redis() -> "redis.Redis":
    return redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)


def register_task(task_id: str) -> None:
    """ثبت تسک‌های واقعی؛ Celery برای شناسه‌ی ناشناخته هم PENDING برمی‌گرداند."""
    get_redis().setex(f"task:{task_id}", TASK_TTL, "1")


def task_known(task_id: str) -> bool:
    return bool(get_redis().exists(f"task:{task_id}"))
