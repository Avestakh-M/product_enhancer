import cv2
import numpy as np

_session = None


def _get_session():
    global _session
    if _session is None:
        from rembg import new_session  # بارگذاری تنبل: فقط در worker
        _session = new_session("u2net")
    return _session


def segment_product(img: np.ndarray) -> np.ndarray:
    """ماسک نرم محصول (۰ تا ۲۵۵) را با U²-Net برمی‌گرداند."""
    from rembg import remove

    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise ValueError("cannot encode image")
    out = remove(buf.tobytes(), session=_get_session(), only_mask=True)
    return cv2.imdecode(np.frombuffer(out, np.uint8), cv2.IMREAD_GRAYSCALE)


def refine_mask(mask: np.ndarray, min_component_ratio: float = 0.02) -> np.ndarray:
    """
    ماسک را تمیز می‌کند:
    ۱) نویز کم‌رنگ حذف می‌شود
    ۲) لکه‌های ریز دور از محصول حذف می‌شوند
    ۳) کمی فرسایش (کاهش هاله‌ی پس‌زمینه)
    ۴) feather برای لبه‌ی نرم
    """
    m = mask.copy()
    m[m < 16] = 0

    binary = (m > 127).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    if n > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        keep = np.where(areas >= areas.max() * min_component_ratio)[0] + 1
        allowed = np.isin(labels, keep)
        m[~allowed] = 0

    m = cv2.erode(m, np.ones((3, 3), np.uint8))
    return cv2.GaussianBlur(m, (0, 0), 1.0)


def apply_background(img, mask, bg_color=(255, 255, 255)):
    """ترکیب آلفا: محصول روی رنگ پس‌زمینه با لبه‌ی نرم."""
    alpha = (mask.astype(np.float32) / 255.0)[..., None]
    bg = np.full_like(img, bg_color, dtype=np.uint8).astype(np.float32)
    return (img.astype(np.float32) * alpha + bg * (1 - alpha)).round().astype(np.uint8)
