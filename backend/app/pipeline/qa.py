from functools import lru_cache

import cv2

from app.config import settings


@lru_cache(maxsize=1)
def _metrics():
    # بارگذاری تنبل: torch و pyiqa فقط وقتی لازم شوند (و فقط در worker) وارد می‌شوند
    import pyiqa
    import torch

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return device, pyiqa.create_metric("brisque", device=device), pyiqa.create_metric("niqe", device=device)


def compute_qa(img_path: str) -> dict:
    import torch

    img = cv2.imread(img_path)
    if img is None:
        raise ValueError("cannot read output image")
    device, brisque, niqe = _metrics()
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype("float32") / 255.0
    tensor = torch.from_numpy(rgb).permute(2, 0, 1).unsqueeze(0).to(device)

    with torch.no_grad():
        b = float(brisque(tensor).item())
        n = float(niqe(tensor).item())

    passed = b < settings.BRISQUE_MAX and n < settings.NIQE_MAX
    return {
        "brisque": b,
        "niqe": n,
        "passed": passed,
        "decision": "auto_accept" if passed else "send_to_review",
    }
