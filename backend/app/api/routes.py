import glob
import io
import mimetypes
import os
import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image

from app import store
from app.cleanup import maybe_purge
from app.config import ensure_dirs, settings
from app.errors import InvalidImageError
from app.pipeline.review_store import list_queue, submit_action
from app.schemas import ReviewAction, TaskStatus, UploadResponse
from app.worker.celery_app import celery_app

router = APIRouter()

CHUNK = 1024 * 1024
EXT_BY_FORMAT = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


async def _read_limited(file: UploadFile, limit: int) -> bytes:
    buf = bytearray()
    while chunk := await file.read(CHUNK):
        buf.extend(chunk)
        if len(buf) > limit:
            raise HTTPException(413, f"حجم فایل بیش از {settings.MAX_UPLOAD_MB} مگابایت است")
    return bytes(buf)


def _validate_image(data: bytes) -> str:
    """محتوای واقعی فایل را با Pillow بررسی می‌کند و پسوند امن برمی‌گرداند."""
    try:
        with Image.open(io.BytesIO(data)) as im:
            fmt = im.format
            width, height = im.size
            im.verify()
    except Exception:
        raise HTTPException(400, "فایل یک تصویر معتبر نیست")
    if fmt not in EXT_BY_FORMAT:
        raise HTTPException(400, "فقط JPEG، PNG و WebP پشتیبانی می‌شود")
    if width * height > settings.MAX_PIXELS:
        raise HTTPException(400, "ابعاد تصویر بیش از حد بزرگ است")
    return EXT_BY_FORMAT[fmt]


@router.post("/upload", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...)):
    data = await _read_limited(file, settings.MAX_UPLOAD_MB * 1024 * 1024)
    ext = _validate_image(data)

    ensure_dirs()
    maybe_purge()

    image_id = uuid.uuid4().hex
    path = os.path.join(settings.UPLOAD_DIR, f"{image_id}{ext}")
    with open(path, "wb") as f:
        f.write(data)

    try:
        # API فقط پیام می‌فرستد؛ کد سنگین پردازش را import نمی‌کند
        task = celery_app.send_task("process_image", args=[path, image_id])
        store.register_task(task.id)
    except Exception:
        os.remove(path)
        raise HTTPException(503, "صف پردازش در دسترس نیست")
    return UploadResponse(task_id=task.id)


@router.get("/status/{task_id}", response_model=TaskStatus)
def get_status(task_id: str):
    res = celery_app.AsyncResult(task_id)
    state = res.state
    if state == "PENDING":
        if not store.task_known(task_id):
            raise HTTPException(404, "شناسه‌ی تسک ناشناخته است")
        return TaskStatus(task_id=task_id, status="pending")
    if state == "FAILURE":
        msg = str(res.info) if isinstance(res.info, InvalidImageError) else "خطای داخلی در پردازش تصویر"
        return TaskStatus(task_id=task_id, status="failed", error=msg)
    if state == "SUCCESS":
        result = res.result or {}
        public = {"image_id": result.get("image_id"), "report": result.get("report")}  # بدون مسیر فایل روی سرور
        return TaskStatus(task_id=task_id, status="success", result=public)
    return TaskStatus(task_id=task_id, status=state.lower())


@router.get("/result/{task_id}")
def download_result(task_id: str):
    res = celery_app.AsyncResult(task_id)
    if res.state != "SUCCESS":
        raise HTTPException(404, "نتیجه هنوز آماده نیست یا با خطا مواجه شده است")

    output_path = (res.result or {}).get("output_path")
    if output_path and os.path.exists(output_path):
        return FileResponse(
            path=output_path,
            media_type="image/jpeg",
            filename=f"standardized_{task_id}.jpg",
        )
    raise HTTPException(404, "فایل خروجی پیدا نشد (ممکن است منقضی شده باشد)")


@router.get("/original/{task_id}")
def get_original(task_id: str):
    res = celery_app.AsyncResult(task_id)
    if res.state != "SUCCESS":
        raise HTTPException(404, "فایل اصلی هنوز آماده نیست یا پردازش انجام نشده است")

    image_id = (res.result or {}).get("image_id")
    if not image_id:
        raise HTTPException(404, "شناسه تصویر پیدا نشد")

    matches = glob.glob(os.path.join(settings.UPLOAD_DIR, f"{image_id}.*"))
    if not matches:
        raise HTTPException(404, "فایل اصلی در سرور پیدا نشد (ممکن است منقضی شده باشد)")

    media_type = mimetypes.guess_type(matches[0])[0] or "application/octet-stream"
    return FileResponse(matches[0], media_type=media_type)


@router.get("/review/queue")
def get_review_queue():
    return list_queue()


@router.post("/review/{task_id}")
def submit_review(task_id: str, body: ReviewAction):
    if not submit_action(task_id, body.action):
        raise HTTPException(404, "Task not in review queue")
    return {"task_id": task_id, "action": body.action}
