# Product Enhancer

**استودیوی خودکار عکس محصول:** هر عکس معمولی را به تصویر استاندارد با زمینه‌ی سفید تبدیل می‌کند.

Product Enhancer یک سامانه وب است که با ترکیب **پردازش تصویر کلاسیک** و **یادگیری عمیق**، عکس‌های معمولی محصول (نور و رنگ نامناسب، پس‌زمینه‌ی شلوغ) را به تصویری استاندارد با زمینه‌ی سفید تبدیل می‌کند.

## ✨ ویژگی‌ها

- **حذف پس‌زمینه** با U²-Net (کتابخانه‌ی `rembg`) و ماسک نرم (feather) برای لبه‌های طبیعی.
- **اصلاح نور و رنگ فقط روی خود محصول:** ابتدا محصول جدا می‌شود، سپس تعادل رنگ سفید و CLAHE بر اساس پیکسل‌های محصول (نه پس‌زمینه) اعمال می‌شود.
- **خروجی استاندارد:** برش دقیق محصول، وسط‌چین، حاشیه‌ی یکسان و بوم مربع (پیش‌فرض ۱۰۰۰×۱۰۰۰).
- **کنترل کیفیت خودکار** با BRISQUE و NIQE و **صف بازبینی انسانی** (ذخیره در Redis).
- **پردازش ناهمگام** با Celery و Redis؛ رابط کاربری هنگام پردازش قفل نمی‌شود.
- **آپلود امن:** محدودیت حجم و ابعاد، بررسی محتوای واقعی فایل و پسوند فهرست‌مجاز.
- **پاک‌سازی خودکار** فایل‌های قدیمی (پیش‌فرض ۲۴ ساعت).

## 🏗️ فناوری‌ها

Python 3.11 · FastAPI · Celery · Redis · OpenCV · rembg · pyiqa · React + Vite · Docker Compose

## 🚀 اجرا

```bash
docker compose up --build        # redis + api (پورت 7860) + worker
cd frontend && npm install && npm run dev    # رابط روی پورت 5173
```

اولین پردازش کمی طول می‌کشد، چون وزن مدل‌ها دانلود و در volume ذخیره می‌شوند (`/data/weights`).

اگر دسترسی به آینه‌ی پیش‌فرض PyPI (علی‌بابا) مشکل دارد:

```bash
PIP_INDEX_URL=https://pypi.org/simple PIP_TRUSTED_HOST=pypi.org docker compose up --build
```

آدرس بک‌اند در فرانت‌اند با `VITE_API_URL` تنظیم می‌شود (`frontend/.env.example`).
فایل `backend/start.sh` برای حالت تک‌کانتینری (مثل Hugging Face Spaces) است.

## ⚙️ تنظیمات (متغیرهای محیطی بک‌اند)

| متغیر | پیش‌فرض | توضیح |
|---|---|---|
| `REDIS_URL` | `redis://localhost:6379/0` | آدرس Redis |
| `CORS_ORIGINS` | `http://localhost:5173,...` | مبداهای مجاز (با کاما جدا کنید) |
| `MAX_UPLOAD_MB` | `10` | سقف حجم آپلود |
| `OUTPUT_SIZE` | `1000` | ضلع بوم خروجی |
| `MARGIN_RATIO` | `0.08` | حاشیه‌ی سفید نسبت به ضلع بوم |
| `FILE_TTL_HOURS` | `24` | مدت نگهداری فایل‌ها |
| `BRISQUE_MAX` / `NIQE_MAX` | `40` / `5` | آستانه‌ی پذیرش خودکار؛ روی نمونه‌های واقعی خودتان کالیبره کنید |
| `CELERY_CONCURRENCY` | `1` | تعداد پردازش همزمان (هر کدام یک مدل در رم دارد) |

## 🔌 API

| مسیر | کاربرد |
|---|---|
| `POST /api/upload` | ارسال تصویر (JPEG / PNG / WebP) |
| `GET /api/status/{id}` | وضعیت پردازش |
| `GET /api/result/{id}` | دریافت خروجی |
| `GET /api/original/{id}` | تصویر اصلی |
| `GET /api/review/queue` | صف بازبینی |
| `POST /api/review/{id}` | `{"action": "approve" \| "reject"}` |

## 🧪 تست

```bash
cd backend
pip install -r requirements-test.txt
pytest
```

تست‌ها بدون torch و rembg اجرا می‌شوند (بخش‌های سنگین mock شده‌اند) و در GitHub Actions هم اجرا می‌شوند.

## 📂 ساختار

```
├── backend/
│   ├── app/
│   │   ├── api/          # مسیرهای FastAPI
│   │   ├── pipeline/     # profiler، classical، segmentation، canvas، qa، review_store
│   │   ├── worker/       # Celery
│   │   ├── config.py  cleanup.py  store.py  errors.py  main.py
│   ├── tests/
│   ├── Dockerfile  start.sh  requirements*.txt
├── frontend/             # React + Vite
├── index.html            # صفحه‌ی معرفی پروژه
└── docker-compose.yml
```
