import os

from app.config import ensure_dirs, settings
from app.errors import InvalidImageError
from app.worker.celery_app import celery_app


@celery_app.task(bind=True, name="process_image", max_retries=2)
def process_image(self, input_path: str, image_id: str):
    # import سنگین عمداً اینجاست تا فقط داخل پردازش worker بارگذاری شود
    from app.pipeline.orchestrator import run_pipeline

    ensure_dirs()
    output_path = os.path.join(settings.OUTPUT_DIR, f"{image_id}_out.jpg")
    try:
        report = run_pipeline(input_path, output_path, image_id, self.request.id)
    except InvalidImageError:
        raise  # تصویر خراب با تلاش مجدد درست نمی‌شود
    except Exception as exc:
        raise self.retry(exc=exc, countdown=5)
    return {"image_id": image_id, "output_path": output_path, "report": report}
