# Currency API 🇮🇷💰

> English version: [README.en.md](README.en.md)

اپ پایتون + داکر که هر ساعت قیمت ارزها رو از [tgju.org](https://www.tgju.org) می‌گیره، توی SQLite ذخیره می‌کنه و از طریق یک اندپوینت محافظت‌شده با API Key در دسترس می‌ذاره.

## معماری

```
tgju.org  ──هر ساعت──►  Scheduler  ──►  Scraper  ──►  SQLite (/data/prices.db)
                                          │
FastAPI (/prices با API Key) ◄────────────┘
```

- **Scheduler**: یک تسک پس‌زمینه‌ی asyncio که موقع استارت بلافاصله یک بار اجرا می‌شه و بعد هر `FETCH_INTERVAL_SECONDS` (پیش‌فرض: ۳۶۰۰ ثانیه = یک ساعت) تکرار می‌شه.
- **Scraper**: صفحه‌ی هر ارز رو با `requests` + `BeautifulSoup` می‌گیره (قیمت مستقیماً داخل HTML هست و نیازی به مرورگر نیست) و قیمت رو از span با `data-col="info.last_trade.PDrCotVal"` درمیاره.
- **دیتابیس**: SQLite با یک ردیف به‌ازای هر ارز که فقط «آخرین قیمت» رو نگه می‌داره و در هر چرخه آپدیت می‌شه.
- **API**: FastAPI با محافظت API Key (هدر `X-API-Key` یا کوئری‌پارام `api_key`).

## فایل‌ها

| فایل | توضیح |
|---|---|
| `app/main.py` | وب‌سرور FastAPI و اندپوینت‌ها |
| `app/scheduler.py` | حلقه‌ی ساعتی و لیست ارزها از `currencies.yml` |
| `app/scraper.py` | اسکرپ کردن صفحات tgju.org |
| `app/database.py` | SQLite (جدول `prices`) |
| `app/config.py` | تنظیمات از متغیرهای محیطی |
| `currencies.yml` | **لیست ارزها — اینجا اضافه/کم کنید** |
| `Dockerfile` / `docker-compose.yml` | اجرای داکری |
| `.env.example` | نمونه تنظیمات (کپی کنید به `.env`) |
| `LICENSE` | لایسنس MIT |

## میرور (اختیاری)

بیلد داکر به‌صورت پیش‌فرض از منابع رسمی (Docker Hub و PyPI) استفاده می‌کنه. اگر این منابع در شبکه‌ی شما کند یا مسدود هستن، می‌تونید موقع بیلد آدرس میرور دلخواه (مثل میرورهای داخلی پارس‌پک) رو با `build-arg` بدید:

```bash
docker build \
  --build-arg BASE_IMAGE=docker.abrha.net/python:3.12-slim \
  --build-arg PIP_INDEX_URL=https://mirror.abrha.net/repository/pypi/simple \
  -t currency-api .
```

یا در `docker-compose.yml` زیر `build:` این خطوط رو اضافه کنید:

```yaml
    build:
      context: .
      args:
        BASE_IMAGE: docker.abrha.net/python:3.12-slim
        PIP_INDEX_URL: https://mirror.abrha.net/repository/pypi/simple
```

## اجرا با داکر

```bash
# 1) تنظیمات API Key
cp .env.example .env
#   فایل .env را باز کنید و مقدار API_KEY را عوض کنید

# 2) اجرا
docker compose up -d --build
```

سرور روی پورت `8000` بالا میاد و دیتابیس توی `./data/prices.db` روی سیستم شما ذخیره می‌شه (دایرکتوری `./data` به `/data` داخل کانتینر مانت می‌شه)، پس با ری‌استارت دیتای شما از بین نمی‌ره.

> اگر پورت 8000 روی سیستمتون اشغاله (مثلاً یه پروژه دیگه در حال اجراست)، فقط نگاشت پورت توی `docker-compose.yml` رو عوض کنید:
>
> ```yaml
> ports:
>   - "8100:8000"   # میزبان:8100 -> داخل کانتینر 8000
> ```
>
> (پورت داخل کانتینر رو دست نزنید، فقط عدد اول یعنی پورت روی سیستم خودتونه.)
>
> نکته: اگر موقع اجرای `docker compose up` خطای `port is already allocated` گرفتید، یه کانتینر قدیمی روی همون پورت در حال اجراست؛ با دستور زیر پیداش کنید:
>
> ```bash
> docker ps --format "table {{.Names}}\t{{.Ports}}"
> ```
> و اگر کانتینر قدیمی خودِ همین پروژه بود، با `docker rm -f currency-api` حذفش کنید.

## استفاده از API

### گرفتن همه قیمت‌ها

```bash
curl -H "X-API-Key: change-me-please" http://localhost:8000/prices
```

نمونه پاسخ:

```json
{
  "count": 3,
  "prices": [
    { "code": "AED", "name": "درهم امارات", "price": 724500, "updated_at": "2026-11-08T14:00:05+03:30" },
    { "code": "EUR", "name": "یورو", "price": 3102000, "updated_at": "2026-11-08T14:00:06+03:30" },
    { "code": "USD", "name": "دلار", "price": 2661100, "updated_at": "2026-11-08T14:00:04+03:30" }
  ]
}
```

### فیلتر یک ارز

```bash
curl -H "X-API-Key: change-me-please" "http://localhost:8000/prices?code=USD"
```

### با کوئری‌پارام هم می‌شه

```bash
curl "http://localhost:8000/prices?api_key=change-me-please&code=USD"
```

بدون یا با کلید اشتباه → `401 Unauthorized`.

سایت خود-داکیومنت (Swagger) هم دارد: `http://localhost:8000/docs`

> نکته: `/health` بدون کلید کار می‌کنه (برای healthcheck داکر).

## اضافه‌کردن ارز جدید

فایل `currencies.yml` رو باز کنید، slug از آخر URL صفحه‌ی ارز موردنظر در tgju.org بردارید و اضافه کنید:

```yaml
  - code: GBP
    slug: price_gbp
    name: پوند انگلیس
```

بعد `docker compose restart` بزنید (یا `docker compose up -d --build`). ارزها موقع استارت اپ توی دیتابیس ساخته می‌شن و در اولین چرخه قیمتشون پر می‌شه.

## اجرای محلی (بدون داکر)

```bash
pip install -r requirements.txt
set API_KEY=change-me-please   # در PowerShell
uvicorn app.main:app --port 8000
```

## تنظیمات

| متغیر | پیش‌فرض | توضیح |
|---|---|---|
| `API_KEY` | `change-me-please` | کلید دسترسی به اندپوینت‌ها (**حتماً عوض کنید**) |
| `FETCH_INTERVAL_SECONDS` | `3600` | فاصله‌ی بین هر چرخه‌ی اسکرپ (ثانیه) |
| `DATABASE_PATH` | `data/prices.db` | مسیر فایل SQLite |
| `CURRENCIES_FILE` | `currencies.yml` | مسیر لیست ارزها |

## لایسنس

این پروژه تحت لایسنس [MIT](LICENSE) منتشر شده است.

> توجه: داده‌ها از سایت tgju.org اسکرپ می‌شن و این پروژه هیچ وابستگی یا تأییدیه‌ای از tgju.org ندارد؛ مسئولیت استفاده از داده‌ها و رعایت قوانین منبع بر عهده‌ی کاربر است.
