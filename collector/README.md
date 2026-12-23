# Collector — راهنمای اجرا و تست

Collector با Python 3.12، HTML عمومی منابع نرخ را می‌خواند و collector/public/rates.json می‌سازد. API پولی یا API key استفاده نمی‌شود.

## منابع
- کابل: https://alanchand.com/currencies-price/kabul — جدول ۲۱ ارزی سرای شهزاده.
- هرات: https://sarafi.af/ — صفحات ارز بازار خراسان.
- نرخ رسمی: https://dab.gov.af/dr/exchange-rates
- طلا: https://www.exchangerates247.com/fa/currency-converter/XAU/AFN/
- نقره: https://www.exchangerates247.com/fa/currency-converter/XAG/AFN/

HTML و سیاست دسترسی سایت ممکن است تغییر کند. CAPTCHA، login یا محدودیت سایت را دور نزن. در خطا، نرخ معتبر قبلی را نگه دار.

## مقاومت در برابر خطا
- هر URL حداکثر ۳ بار با timeout محدود تلاش می‌شود.
- شکست یک منبع منابع دیگر را متوقف نمی‌کند.
- ردیف مفقود یا جهشی بیش از ۲۰٪ از cache قبلی نگه داشته می‌شود.
- منبع معیوب با stale/partial مشخص می‌شود.
- اگر خط آخرین به‌روزرسانی تاریخ نداشت، پارسر تاریخ را از کنار ساعت سطر دالر می‌خواند؛ از تاریخ تیتر «امروز» برای روز انتشار استفاده نمی‌کند.
- تاریخ کابل: پارسر ابتدا تاریخ صریح کنار خط «آخرین به‌روزرسانی» یا در سطر دالر را ترجیح می‌دهد. در قالب فعلی صفحه که خط به‌روزرسانی فقط ساعت دارد، تاریخ صریح عنوان «نرخ اسعار امروز» فقط وقتی استفاده می‌شود که سطر دالر تاریخ مستقل نداشته باشد. نرخ کابل پس از ۲۴ ساعت stale می‌شود، ولی هر ۳۰ دقیقه دوباره بررسی می‌شود.
- داده mock فقط برای تست است.
- اگر هیچ داده واقعی و cache معتبر وجود نداشته باشد، فایل قبلی حذف نمی‌شود.
- فایل خروجی به شکل اتمیک جایگزین می‌شود.

## تست آفلاین
از ریشه مخزن:

    cd collector
    python -m unittest discover -s tests -v
    python -m collector.main --out public --source mock

تست‌ها باید از HTML fixture استفاده کنند و به اینترنت نیاز نداشته باشند.

## اجرای واقعی

    python -m collector.main --out public --source real

این دستور به اینترنت نیاز دارد. نتیجه را برای هر منبع جدا بررسی کن.

## Workflow و انتشار
- فایل: .github/workflows/rates.yml
- شاخه پیش‌فرض: main
- نام: Update rates
- زمان‌بندی: هر روز، دقیقه 07 و 37 هر ساعت، timezone Asia/Kabul.
- workflow_dispatch فقط برای آزمایش دستی است.
- Workflow ابتدا آخرین JSON منتشرشده در GitHub Pages را به‌عنوان cache به پوشه public برمی‌گرداند، تست‌های آفلاین را اجرا می‌کند، سپس Collector واقعی را می‌سازد و همان پوشه را بدون Commit مکرر به GitHub Pages منتشر می‌کند.
- RATE_SOURCE از Repository Variable خوانده می‌شود؛ مقدار پیش‌فرض Workflow برابر real است.

GitHub اجرای زمان‌بندی را دقیق تضمین نمی‌کند؛ برای تأیید خودکار بودن، باید run با event=schedule در Actions دیده شود.

## خروجی
فایل: collector/public/rates.json  
صفحه زنده: https://hussaini021.github.io/afghan_exchange/rates.json  
قرارداد کامل: docs/API_CONTRACT.md
