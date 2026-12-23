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
- پارسر فقط HTML قابل‌مشاهده را می‌خواند و script/style/noscript را حذف می‌کند. تاریخ نرخ به ترتیب از زیر ساعت سطر USD، تاریخ صریح همان بلوک خط به‌روزرسانی، و در نبود هر دو از تیتر امروز گرفته می‌شود. تاریخ ردیف‌های ارزهای دیگر هرگز به USD تعمیم داده نمی‌شود.
- تاریخ کابل: اول روز درج‌شده زیر ساعت USD؛ سپس روز صریح همان بلوک قابل‌مشاهدهٔ به‌روزرسانی؛ در نبود هر دو، تاریخ تیتر «نرخ اسعار امروز». تاریخ EUR/PKR را به USD تعمیم نده. نرخ کابل پس از ۲۴ ساعت stale می‌شود؛ Collector هر اجرای Cron صفحه را مجدداً بررسی می‌کند.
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
