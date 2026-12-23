# Afghan Exchange — مخزن نرخ‌ها و انتشار

این مخزن آنلاین بخش **Collector و انتشار داده** پروژه Afghan Exchange است. وظیفه‌اش خواندن صفحه‌های عمومی نرخ ارز/فلزات، ساخت rates.json و انتشار آن با GitHub Actions و GitHub Pages است.

> توجه: در درخت فعلی این مخزن، سورس Android (پوشه app، فایل‌های Java/XML و Gradle) وجود ندارد. سورس کامل Android Studio به‌صورت بستهٔ جداگانه نگهداری می‌شود. برای تغییر Android، از بستهٔ کامل پروژه استفاده کن و مسیرهای app را در این مخزن فرض نکن.

## وضعیت و زمان‌بندی

- شاخهٔ پیش‌فرض: main
- Workflow: .github/workflows/rates.yml
- نام Workflow در Actions: Update rates
- زمان‌بندی ثبت‌شده: هر روز در دقیقه‌های 07 و 37 هر ساعت، timezone برابر Asia/Kabul؛ یعنی تقریباً هر ۳۰ دقیقه در تمام شبانه‌روز.
- workflow_dispatch برای اجرای آزمایشی دستی باقی مانده است؛ تازه‌سازی عادی باید خودکار باشد.
- GitHub ممکن است اجرای زمان‌بندی را عقب بیندازد یا در شرایط خاص حذف کند. اجرای schedule باید در تاریخچه Actions با event=schedule تأیید شود.

## اجرای تست Collector

از ریشه مخزن:

    cd collector
    python -m unittest discover -s tests -v

ساخت داده آزمایشی:

    python -m collector.main --out public --source mock

اجرای واقعی با اینترنت:

    python -m collector.main --out public --source real

تست‌ها باید با HTML fixture آفلاین اجرا شوند؛ برای سبز شدن تست واحد نباید به سایت زنده وابسته بود.

## منابع عمومی

- کابل: جدول ۲۱ ارزی Alanchand در https://alanchand.com/currencies-price/kabul
- هرات: صفحات بازار خراسان Sarafi در https://sarafi.af/
- نرخ رسمی: د افغانستان بانک در https://dab.gov.af/dr/exchange-rates
- طلا: جدول عمومی XAU/AFN در https://www.exchangerates247.com/fa/currency-converter/XAU/AFN/
- نقره: جدول عمومی XAG/AFN در https://www.exchangerates247.com/fa/currency-converter/XAG/AFN/

این Collector از API پولی یا API key استفاده نمی‌کند؛ فقط HTML عمومی را می‌خواند. دسترسی خودکار به صفحات عمومی می‌تواند با تغییر HTML یا شرایط سایت محدود شود. هیچ CAPTCHA، login یا محدودیت فنی را دور نزن.

## انتشار

پیش از اجرای Collector، Workflow آخرین rates.json منتشرشده روی GitHub Pages را به‌عنوان cache قبلی دریافت می‌کند. Collector داده‌های تازه را با حفظ نرخ‌های معتبر قبلی می‌سازد و سپس collector/public بدون Commit مکرر به main در GitHub Pages منتشر می‌شود. این روش از تعارض Commitهای هم‌زمان جلوگیری می‌کند و cache بین اجراها حفظ می‌شود.

آدرس زنده:
https://hussaini021.github.io/afghan_exchange/rates.json

## مستندات

- راهنمای فنی ایجنت‌ها: docs/AGENT_GUIDE_FA.md
- پرامپت شروع گفتگوی ایجنت: PROJECT_PROMPT_FA.md
- قرارداد JSON: docs/API_CONTRACT.md
- نقشه راه: docs/ROADMAP.md
- راهنمای Collector: collector/README.md

## نکته‌های مهم

- generated_at زمان ساخت JSON است، نه زمان واقعی اعلام نرخ بازار.
- تاریخ نرخ کابل از خط آخرین به‌روزرسانی یا تاریخ کنار ساعت سطر دالر استخراج می‌شود؛ تاریخ تیتر امروز به‌تنهایی مبنای تازگی نیست.
- در Alanchand تاریخ «امروز» با تاریخ آخرین نرخ فرق دارد؛ تاریخ نرخ باید از خط «آخرین به‌روزرسانی» خوانده شود.
- نرخ کابل پس از ۲۴ ساعت بدون انتشار نرخ تازه stale می‌شود؛ اپ و GitHub همچنان تقریباً هر ۳۰ دقیقه منبع را بررسی می‌کنند. زمان بررسی گوشی با زمان انتشار نرخ بازار یکی نیست.
- زمان منبع در markets.kabul.source_updated_at و precious_metals.*.updated_at نگهداری می‌شود.
- وضعیت live/partial/stale/unavailable را بررسی کن؛ سبز بودن Workflow به‌تنهایی تازه‌بودن تمام منابع را ثابت نمی‌کند.
- هنگام قطعی منبع یا جدول ناقص، آخرین نرخ معتبر را حفظ کن.
- ارقام PKR/INR/JPY در جدول کابل برای ۱۰۰۰ واحد و تومان برای ۱٬۰۰۰٬۰۰۰ واحد اعلام می‌شوند؛ Collector نرخ را به ازای یک واحد تبدیل می‌کند.
- schema فعلی نسخه ۲ است؛ تغییر قرارداد باید هم‌زمان در Collector و مصرف‌کننده‌های Android هماهنگ شود.
