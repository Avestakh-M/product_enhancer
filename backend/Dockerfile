FROM python:3.11-slim-bookworm

WORKDIR /app

# وابستگی‌های سیستمی: کتابخانه‌های OpenCV، سرور Redis (فقط برای حالت تک‌کانتینری)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    redis-server \
    && rm -rf /var/lib/apt/lists/*

# آینه‌ی PyPI قابل تغییر است؛ برای PyPI رسمی:
#   docker compose build --build-arg PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/
ARG PIP_TRUSTED_HOST=mirrors.aliyun.com

COPY requirements.txt .

# ۱. نسخه‌ی سبک PyTorch (CPU) از سرور رسمی
RUN pip install --no-cache-dir torch==2.4.0 torchvision==0.19.0 \
    --index-url https://download.pytorch.org/whl/cpu --trusted-host download.pytorch.org

# ۲. بقیه‌ی پکیج‌ها، با تلاش مجدد در صورت قطعی اینترنت
RUN pip install --no-cache-dir --retries 10 --timeout 120 \
    -i "$PIP_INDEX_URL" --trusted-host "$PIP_TRUSTED_HOST" -r requirements.txt

# کاربر غیر root
RUN useradd --uid 1000 --create-home app \
    && mkdir -p /data/uploads /data/outputs /data/weights \
    && chown -R app:app /data /app

# وزن مدل‌ها در volume می‌مانند و با هر build دوباره دانلود نمی‌شوند
ENV U2NET_HOME=/data/weights/u2net \
    TORCH_HOME=/data/weights/torch \
    PYTHONUNBUFFERED=1

COPY --chown=app:app . .
RUN chmod +x start.sh

USER app
EXPOSE 7860
CMD ["./start.sh"]
