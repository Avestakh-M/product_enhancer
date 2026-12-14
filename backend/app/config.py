import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Product Enhancer"
    REDIS_URL: str = "redis://localhost:6379/0"
    DATA_ROOT: str = "/data"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # آپلود
    MAX_UPLOAD_MB: int = 10
    MAX_PIXELS: int = 40_000_000
    FILE_TTL_HOURS: int = 24

    # پردازش
    MAX_INPUT_SIDE: int = 2048      # ورودی‌های بزرگ‌تر قبل از پردازش کوچک می‌شوند
    OUTPUT_SIZE: int = 1000         # خروجی مربع OUTPUT_SIZE × OUTPUT_SIZE
    MARGIN_RATIO: float = 0.08      # حاشیه‌ی سفید اطراف محصول (نسبت به ضلع بوم)
    JPEG_QUALITY: int = 92

    # آستانه‌های کنترل کیفیت (روی نمونه‌های واقعی خودتان کالیبره کنید)
    BRISQUE_MAX: float = 40.0
    NIQE_MAX: float = 5.0

    @property
    def UPLOAD_DIR(self) -> str:
        return os.path.join(self.DATA_ROOT, "uploads")

    @property
    def OUTPUT_DIR(self) -> str:
        return os.path.join(self.DATA_ROOT, "outputs")

    @property
    def WEIGHTS_DIR(self) -> str:
        return os.path.join(self.DATA_ROOT, "weights")


settings = Settings()


def ensure_dirs() -> None:
    """ساخت پوشه‌های ذخیره‌سازی (در زمان راه‌اندازی، نه هنگام import)."""
    for d in (settings.UPLOAD_DIR, settings.OUTPUT_DIR, settings.WEIGHTS_DIR):
        os.makedirs(d, exist_ok=True)
