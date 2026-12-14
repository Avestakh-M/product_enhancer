import os
import time

from app.config import settings

_INTERVAL = 600
_last_run = 0.0


def purge_old_files(ttl_hours: int | None = None) -> int:
    """فایل‌های آپلود و خروجی قدیمی‌تر از TTL را حذف می‌کند."""
    ttl = (ttl_hours if ttl_hours is not None else settings.FILE_TTL_HOURS) * 3600
    cutoff = time.time() - ttl
    removed = 0
    for directory in (settings.UPLOAD_DIR, settings.OUTPUT_DIR):
        if not os.path.isdir(directory):
            continue
        with os.scandir(directory) as it:
            for entry in it:
                try:
                    if entry.is_file() and entry.stat().st_mtime < cutoff:
                        os.remove(entry.path)
                        removed += 1
                except OSError:
                    pass
    return removed


def maybe_purge() -> None:
    """حداکثر هر ۱۰ دقیقه یک بار پاک‌سازی انجام می‌دهد."""
    global _last_run
    now = time.time()
    if now - _last_run >= _INTERVAL:
        _last_run = now
        purge_old_files()
