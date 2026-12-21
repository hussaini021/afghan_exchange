# Collector

هر ۳۰ دقیقه (۸ صبح تا ۵ عصر کابل، به‌جز جمعه) نرخ‌ها را می‌گیرد، `rates.json` می‌سازد و روی GitHub Pages می‌گذارد.
فقط Python استاندارد؛ نیازی به `pip install` نیست.

## اجرا و تست محلی
```bash
cd collector
python -m unittest discover -s tests -v
python -m collector.main --out public
```

## راه‌اندازی در GitHub (یک‌بار)
1. ریپو **Public** باشد (Pages رایگان فقط برای ریپوی عمومی است). هیچ رمزی داخلش نگذارید.
2. Settings → Pages → Source: **GitHub Actions**
3. تب Actions → «Update rates» → **Run workflow**
4. آدرس نهایی: `https://<USERNAME>.github.io/<REPO>/rates.json`

> فایل workflow باید در ریشه ریپو، یعنی `.github/workflows/` باشد (نه داخل پوشه collector).
