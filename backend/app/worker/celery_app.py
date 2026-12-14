from celery import Celery

from app.config import settings

celery_app = Celery(
    "product_enhancer",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.worker.tasks"],  # به Celery می‌گوید تسک‌ها کجا هستند
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    result_expires=settings.FILE_TTL_HOURS * 3600,
    worker_prefetch_multiplier=1,   # هر worker هر بار فقط یک تصویر سنگین می‌گیرد
    task_soft_time_limit=240,
    task_time_limit=300,
)
