import logging

import cv2
import numpy as np

from app.config import settings
from app.errors import InvalidImageError

from app.pipeline.segmentation import refine_mask, segment_product
from app.pipeline.profiler import profile_image
from app.pipeline.classical import run_classical
from app.pipeline.canvas import compose_on_canvas
from app.pipeline.qa import compute_qa

from app.pipeline.review_store import enqueue_for_review

logger = logging.getLogger(__name__)

MIN_FOREGROUND_RATIO = 0.005


def _limit_side(img, max_side):
    h, w = img.shape[:2]
    if max(h, w) <= max_side:
        return img
    s = max_side / max(h, w)
    return cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)


def run_pipeline(input_path, output_path, image_id, task_id=None):
    img = cv2.imread(input_path, cv2.IMREAD_COLOR)
    if img is None:
        raise InvalidImageError("تصویر قابل خواندن نیست")
    img = _limit_side(img, settings.MAX_INPUT_SIDE)

    # ۱. ابتدا محصول جدا می‌شود تا اصلاح نور و رنگ فقط بر اساس خود محصول باشد
    mask = refine_mask(segment_product(img))
    segmented = float((mask > 127).mean()) >= MIN_FOREGROUND_RATIO
    fg_mask = mask if segmented else None

    # ۲. تحلیل و اصلاح کلاسیک
    profile = profile_image(img, fg_mask)
    enhanced = run_classical(img, profile, fg_mask)

    # ۳. برش، وسط‌چین و قرار دادن روی بوم مربع سفید
    #    اگر محصولی پیدا نشد، کل تصویر (بدون حذف پس‌زمینه) روی بوم قرار می‌گیرد
    canvas_mask = mask if segmented else np.full(img.shape[:2], 255, np.uint8)
    out = compose_on_canvas(
        enhanced, canvas_mask, settings.OUTPUT_SIZE, settings.MARGIN_RATIO
    )
    cv2.imwrite(output_path, out, [cv2.IMWRITE_JPEG_QUALITY, settings.JPEG_QUALITY])

    # ۴. ارزیابی کیفیت؛ اگر خود QA خطا بدهد، تصویر برای بازبینی انسانی می‌رود
    try:
        qa = compute_qa(output_path)
    except Exception:
        logger.exception("QA failed")
        qa = {"error": "QA failed", "passed": False, "decision": "send_to_review"}

    if qa["decision"] == "send_to_review":
        enqueue_for_review(task_id or image_id, {
            "task_id": task_id or image_id,
            "image_id": image_id,
            "qa": qa,
            "profile": profile,
            "reviewed": False,
        })

    return {"profile": profile, "qa": qa, "segmented": segmented}
