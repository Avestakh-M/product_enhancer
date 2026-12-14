# syntax=docker/dockerfile:1
FROM python:3.11-slim-bookworm

WORKDIR /app

# تغییر سرور دبیان به سرور آینه علی‌بابا برای جلوگیری از تایم‌اوت
RUN sed -i 's|http://deb.debian.org|http://mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources 2>/dev/null || \
    sed -i 's|http://deb.debian.org|http://mirrors.aliyun.com|g' /etc/apt/sources.list

# وابستگی‌های سیستمی: کتابخانه‌های OpenCV و سرور Redis
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    redis-server \
    && rm -rf /var/lib/apt/lists/*

# آینه‌های قابل تغییر
ARG PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
ARG PIP_TRUSTED_HOST=pypi.tuna.tsinghua.edu.cn

COPY requirements.txt .

# نصب ابزار uv
RUN pip install --no-cache-dir uv

# تنظیم تایم‌اوت در uv
ENV UV_HTTP_TIMEOUT=30 \
    UV_HTTP_RETRIES=3 \
    UV_CONCURRENT_DOWNLOADS=4 \
    UV_INSECURE_HOST=download.pytorch.org,${PIP_TRUSTED_HOST}

# ۱. نصب نسخه سبک PyTorch (CPU) با کش دائمی
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system \
    torch==2.4.0 torchvision==0.19.0 \
    --index-url https://download.pytorch.org/whl/cpu

# ۲. نصب بقیه پکیج‌ها با کش دائمی
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system \
    -i "${PIP_INDEX_URL}" \
    --trusted-host "${PIP_TRUSTED_HOST}" \
    -r requirements.txt

# ساخت کاربر غیر root و پوشه‌های داده
RUN useradd --uid 1000 --create-home app \
    && mkdir -p /data/uploads /data/outputs /data/weights \
    && chown -R app:app /data /app

# مسیر ذخیره وزن مدل‌ها
ENV U2NET_HOME=/data/weights/u2net \
    TORCH_HOME=/data/weights/torch \
    PYTHONUNBUFFERED=1

# کپی کردن کدهای پروژه در آخرین مرحله (برای استفاده بهتر از کش)
COPY --chown=app:app . .
RUN chmod +x start.sh

USER app
EXPOSE 7860
CMD ["./start.sh"]