import cv2
import numpy as np

PROFILE_SIDE = 800  # معیار وضوح (Laplacian) به اندازه‌ی تصویر وابسته است؛ در اندازه‌ی ثابت می‌سنجیم


def profile_image(img: np.ndarray, mask: np.ndarray | None = None) -> dict:
    """
    مشخصات نوری تصویر را می‌سنجد.
    اگر ماسک محصول داده شود، آمار فقط روی خود محصول محاسبه می‌شود تا
    پس‌زمینه‌ی شلوغ یا رنگی روی تشخیص اثر نگذارد.
    """
    h, w = img.shape[:2]
    scale = PROFILE_SIDE / max(h, w)
    small = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else img

    sel = None
    if mask is not None:
        m = cv2.resize(mask, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST) > 127
        if m.mean() >= 0.01:
            sel = m

    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    lap = cv2.Laplacian(gray, cv2.CV_64F)

    if sel is not None:
        core = cv2.erode(sel.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        lap_px = lap[core] if core.any() else lap[sel]  # لبه‌ی ماسک را در وضوح حساب نمی‌کنیم
        gray_px = gray[sel]
        bgr_px = small[sel].astype(np.float32)
    else:
        lap_px = lap.ravel()
        gray_px = gray.ravel()
        bgr_px = small.reshape(-1, 3).astype(np.float32)

    mean_b = float(gray_px.mean())
    contrast = float(gray_px.std())
    sharp = float(lap_px.var())

    # رنگ‌زدگی
    b, g, r = (float(bgr_px[:, i].mean()) for i in range(3))
    color_cast = abs(r - g) + abs(g - b)

    return {
        "width": int(w),
        "height": int(h),
        "mean_brightness": mean_b,
        "contrast": contrast,
        "sharpness": sharp,
        "color_cast": color_cast,
        "foreground_only": sel is not None,
        "underexposed": mean_b < 80,
        "overexposed": mean_b > 180,
        "low_contrast": contrast < 40,
        "blurry": sharp < 100,
        "needs_color_correction": color_cast > 15,
    }
