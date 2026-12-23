# پرامپت ایجنت — Afghan Exchange

ابتدا docs/AGENT_GUIDE_FA.md را بخوان؛ آن سند مرجع اصلی معماری و عیب‌یابی است.

## هشدار محدوده
مخزن hussaini021/afghan_exchange در حال حاضر شامل Collector، تست‌ها، Workflow و داده GitHub Pages است؛ سورس Android در این مخزن وجود ندارد. بسته کامل Android Studio جداگانه است. برای تغییر Java/XML/WorkManager، بسته کامل را از صاحب پروژه دریافت و باز کن؛ مسیر app را در این مخزن فرض نکن.

## اصول ثابت
- اپ Java + XML + ViewBinding است؛ Kotlin و Compose اضافه نکن.
- applicationId: com.murtazahussaini.afghanexchange.
- Cache-first: کش محلی اول نمایش داده شود.
- نرخ قبلی معتبر در خطای شبکه حفظ شود.
- منبع‌ها مستقل باشند؛ خرابی یکی نباید بقیه را متوقف کند.
- زمان منبع را از زمان تولید JSON و زمان sync گوشی جدا نگه دار.
- API پولی، کلید یا token اضافه نکن.
- محدودیت دسترسی سایت، CAPTCHA یا login را دور نزن.
- تست‌های Parser با HTML fixture و آفلاین باشند.
- Build یا تستی را که انجام نشده موفق اعلام نکن.

## زمان‌بندی GitHub فعلی
Workflow: .github/workflows/rates.yml  
Cron: 7,37 * * * *  
Timezone: Asia/Kabul  
اجراهای برنامه‌ریزی‌شده تمام روز، هر روز، هر نیم ساعت درخواست می‌شوند. GitHub ممکن است با تأخیر اجرا کند یا اجرا را حذف کند؛ تاریخچه را با event=schedule تأیید کن. اجرای دستی فقط آزمایش است.

## منابع
- کابل: جدول ۲۱ ارز Alanchand.
- هرات: Sarafi.af.
- رسمی: Da Afghanistan Bank.
- طلا و نقره: ExchangeRates247 XAU/AFN و XAG/AFN.
- هیچ API پولی یا API key استفاده نشود.

## تست Collector
    cd collector
    python -m unittest discover -s tests -v
    python -m collector.main --out public --source mock

اجرای واقعی (نیازمند اینترنت):
    python -m collector.main --out public --source real

## گزارش باگ
همیشه این موارد را به صاحب پروژه به دری ساده بگو:
1. مشکل و علت واقعی.
2. فایل‌ها/کلاس‌های تغییرکرده.
3. دستور تست و نتیجه واقعی.
4. مواردی که هنوز تأیید نشده‌اند.
5. اقدام مورد نیاز صاحب پروژه.


## نسخه Android و قانون تاریخ نرخ کابل
نسخه فعلی بسته Android اصلاح‌شده 0.3.0 با versionCode=3 است. در صفحه Alanchand تیتر «امروز» ممکن است تاریخ روز جاری را نشان دهد، اما خط «آخرین به‌روزرسانی» تاریخ واقعی آخرین نرخ را جداگانه دارد. پارسر فقط تاریخ کنار همان خط را بخواند؛ اگر تاریخ موجود نیست، نرخ را تازه فرض نکن. نرخ کابل با عمر بیش از ۲۴ ساعت stale است؛ بررسی خودکار هر ۳۰ دقیقه انجام می‌شود.
