import cv2
import numpy as np


def _foreground(mask):
    if mask is None:
        return None
    sel = mask > 127
    return sel if sel.mean() >= 0.01 else None


def auto_white_balance(img, mask=None):
    """تعادل رنگ سفید در LAB؛ با ماسک، میانگین فقط از خود محصول گرفته می‌شود."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    sel = _foreground(mask)
    a_ch, b_ch = lab[:, :, 1], lab[:, :, 2]
    avg_a = float(a_ch[sel].mean() if sel is not None else a_ch.mean())
    avg_b = float(b_ch[sel].mean() if sel is not None else b_ch.mean())
    lab[:, :, 1] -= (avg_a - 128) * (lab[:, :, 0] / 255.0) * 1.1
    lab[:, :, 2] -= (avg_b - 128) * (lab[:, :, 0] / 255.0) * 1.1
    lab = np.clip(lab, 0, 255).astype(np.uint8)
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def apply_clahe(img, clip=2.0):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=(8, 8))
    l = clahe.apply(l)
    return cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)


def denoise(img):
    return cv2.bilateralFilter(img, d=7, sigmaColor=50, sigmaSpace=50)


def unsharp(img, amount=0.5):
    blurred = cv2.GaussianBlur(img, (0, 0), 3)
    return cv2.addWeighted(img, 1 + amount, blurred, -amount, 0)


def run_classical(img, profile, mask=None):
    if profile.get("needs_color_correction"):
        img = auto_white_balance(img, mask)
    if profile.get("low_contrast") or profile.get("underexposed"):
        img = apply_clahe(img)
    if profile.get("blurry"):
        img = denoise(img)
        img = unsharp(img)
    return img
