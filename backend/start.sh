#!/bin/bash
# حالت تک‌کانتینری (مثلاً Hugging Face Spaces). برای استقرار معمولی از docker-compose.yml
# استفاده کنید که Redis، API و worker را در سرویس‌های جدا اجرا می‌کند.
set -euo pipefail

mkdir -p /data/uploads /data/outputs /data/weights

echo "=== Starting Redis ==="
redis-server --daemonize yes --bind 127.0.0.1 --port 6379 --dir /tmp --save "" --appendonly no
for _ in $(seq 1 20); do
  redis-cli ping >/dev/null 2>&1 && break
  sleep 0.5
done
redis-cli ping || { echo "Redis failed to start"; exit 1; }

echo "=== Starting Celery worker ==="
celery -A app.worker.celery_app.celery_app worker --loglevel=info --concurrency="${CELERY_CONCURRENCY:-1}" &
CELERY_PID=$!

echo "=== Starting FastAPI on port 7860 ==="
uvicorn app.main:app --host 0.0.0.0 --port 7860 &
API_PID=$!

trap 'kill "$CELERY_PID" "$API_PID" 2>/dev/null || true' TERM INT

# اگر هر کدام بمیرد، کانتینر هم با خطا خارج می‌شود تا ری‌استارت شود
wait -n
echo "A service exited; shutting down" >&2
kill "$CELERY_PID" "$API_PID" 2>/dev/null || true
exit 1
