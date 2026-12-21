# afghan-exchange-data

ریپوی عمومی داده‌های نرخ ارز. فقط یک کار می‌کند:
هر ۳۰ دقیقه (۸ صبح تا ۵ عصر کابل، جمعه تعطیل) نرخ‌ها را می‌گیرد و `rates.json` را منتشر می‌کند.

- آدرس داده: `https://<USERNAME>.github.io/afghan-exchange-data/rates.json`
- کد برنامه اندروید و پنل مدیریت **اینجا نیست** (در ریپوی خصوصی است).
- هیچ رمز یا کلیدی در این ریپو نگذارید.

## راه‌اندازی
1. Settings → Pages → Source: **GitHub Actions**
2. Actions → Update rates → **Run workflow**

## تست محلی
```
cd collector
python -m unittest discover -s tests -v
python -m collector.main --out public
```
