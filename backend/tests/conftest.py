import os
import tempfile

# باید قبل از import شدن app تنظیم شود
os.environ.setdefault("DATA_ROOT", tempfile.mkdtemp(prefix="sis-test-"))

import fakeredis
import pytest

from app import store


@pytest.fixture(autouse=True)
def fake_redis(monkeypatch):
    r = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(store, "get_redis", lambda: r)
    return r
