import cv2
import numpy as np

MAX_UPSCALE = 2.0  # تصویر کوچک را بیش از حد بزرگ نمی‌کنیم تا محو نشود


def compose_on_canvas(img, mask, size=1000, margin_ratio=0.08, bg=(255, 255, 255)):
    """
    محصول را به اندازه‌ی جعبه‌ی محدودکننده می‌برد، با حفظ نسبت ابعاد کوچک/بزرگ می‌کند
    و روی بوم مربع سفید وسط‌چین می‌کند. اگر ماسک خالی باشد None برمی‌گردد.
    """
    ys, xs = np.where(mask > 127)
    if xs.size == 0:
        return None
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    crop = img[y0:y1, x0:x1]
    alpha = mask[y0:y1, x0:x1]

    inner = size * (1 - 2 * margin_ratio)
    h, w = crop.shape[:2]
    scale = min(inner / max(h, w), MAX_UPSCALE)
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    crop = cv2.resize(crop, (nw, nh), interpolation=interp)
    alpha = cv2.resize(alpha, (nw, nh), interpolation=interp)

    canvas = np.full((size, size, 3), bg, dtype=np.uint8)
    ox, oy = (size - nw) // 2, (size - nh) // 2
    a = (alpha.astype(np.float32) / 255.0)[..., None]
    region = canvas[oy:oy + nh, ox:ox + nw].astype(np.float32)
    canvas[oy:oy + nh, ox:ox + nw] = (crop.astype(np.float32) * a + region * (1 - a)).round().astype(np.uint8)
    return canvas
