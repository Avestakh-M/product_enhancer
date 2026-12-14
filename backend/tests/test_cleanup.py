import os
import time

from app.cleanup import purge_old_files
from app.config import ensure_dirs, settings


def test_purge_removes_only_expired_files():
    ensure_dirs()
    old = os.path.join(settings.UPLOAD_DIR, "old.jpg")
    new = os.path.join(settings.OUTPUT_DIR, "new.jpg")
    for p in (old, new):
        open(p, "wb").close()
    past = time.time() - 48 * 3600
    os.utime(old, (past, past))
    assert purge_old_files(24) == 1
    assert not os.path.exists(old) and os.path.exists(new)
