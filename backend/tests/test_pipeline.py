import cv2
import numpy as np

from app.pipeline.canvas import compose_on_canvas
from app.pipeline.classical import auto_white_balance, run_classical
from app.pipeline.profiler import profile_image
from app.pipeline.segmentation import apply_background, refine_mask


def test_profile_flags_dark_image():
    img = np.full((300, 400, 3), 30, np.uint8)
    p = profile_image(img)
    assert p["underexposed"] and p["low_contrast"]
    assert p["width"] == 400 and p["height"] == 300


def test_profile_uses_foreground_only():
    img = np.full((200, 200, 3), (0, 0, 255), np.uint8)       # پس‌زمینه‌ی قرمز
    img[60:140, 60:140] = (128, 128, 128)                      # محصول خاکستری
    mask = np.zeros((200, 200), np.uint8)
    mask[60:140, 60:140] = 255
    assert profile_image(img)["needs_color_correction"]
    p = profile_image(img, mask)
    assert p["foreground_only"] and not p["needs_color_correction"]


def test_white_balance_removes_cast_on_foreground():
    img = np.full((100, 100, 3), (160, 128, 100), np.uint8)    # رنگ‌زدگی نارنجی/آبی
    out = auto_white_balance(img)
    cast = lambda a: abs(float(a[..., 2].mean()) - float(a[..., 1].mean())) + abs(float(a[..., 1].mean()) - float(a[..., 0].mean()))
    assert cast(out) < cast(img)


def test_run_classical_applies_only_needed_steps():
    img = np.random.RandomState(0).randint(90, 170, (64, 64, 3), dtype=np.uint8)
    untouched = run_classical(img.copy(), {})
    assert np.array_equal(untouched, img)


def test_apply_background_soft_edges():
    img = np.zeros((10, 10, 3), np.uint8)
    mask = np.zeros((10, 10), np.uint8)
    mask[:, :5] = 255
    mask[:, 5] = 128
    out = apply_background(img, mask)
    assert out[0, 0].tolist() == [0, 0, 0]
    assert out[0, 9].tolist() == [255, 255, 255]
    assert 100 < out[0, 5, 0] < 160


def test_refine_mask_drops_specks():
    mask = np.zeros((200, 200), np.uint8)
    mask[50:150, 50:150] = 255
    mask[5:7, 5:7] = 255                                         # لکه‌ی ریز
    out = refine_mask(mask)
    assert out[6, 6] == 0 and out[100, 100] > 200


def test_compose_centers_product_on_square_white_canvas():
    img = np.full((300, 600, 3), 40, np.uint8)
    mask = np.zeros((300, 600), np.uint8)
    mask[100:200, 400:550] = 255                                 # محصول گوشه‌ی تصویر است
    out = compose_on_canvas(img, mask, size=500, margin_ratio=0.1)
    assert out.shape == (500, 500, 3)
    assert out[0, 0].tolist() == [255, 255, 255]
    ys, xs = np.where(out.mean(axis=2) < 250)
    assert abs((xs.min() + xs.max()) / 2 - 250) <= 2
    assert abs((ys.min() + ys.max()) / 2 - 250) <= 2
    assert xs.min() >= 50 - 1 and xs.max() <= 450 + 1            # حاشیه‌ی ۱۰٪ رعایت شده


def test_compose_empty_mask_returns_none():
    assert compose_on_canvas(np.zeros((10, 10, 3), np.uint8), np.zeros((10, 10), np.uint8)) is None
