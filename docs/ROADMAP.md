# نقشه راه و وضعیت فعلی مخزن

آخرین بازبینی: ۲۳ دسامبر ۲۰۲۶.

| بخش | وضعیت |
|---|---|
| Collector Python و HTML parserها | پیاده‌سازی شده |
| تست‌های آفلاین Collector | ۲۳ تست در آخرین run موفق گزارش شده |
| rates.json schema v2 | پیاده‌سازی شده |
| GitHub Actions و GitHub Pages | پیاده‌سازی شده |
| Cron هر ۳۰ دقیقه در همه روزها و ساعات کابل | در Workflow ثبت شده؛ اجرای schedule بعد از تغییر باید تأیید شود |
| Android Java/XML | سورس در بسته Android Studio جداگانه است، نه در این مخزن آنلاین |
| Android cache + WorkManager + direct HTML برای کابل/طلا/نقره | در بسته جداگانه پیاده‌سازی شده؛ Build دستگاهی نیازمند تأیید است |
| مسیر مستقیم هرات و DAB در هر نصب | باقی مانده؛ در حال حاضر Android از feed مرکزی Pages برای تکمیل آن‌ها استفاده می‌کند |
| تبلیغات Afghan Ads Network و پنل مدیریت | باقی مانده |
| آمار، گزارش و ضدتقلب | باقی مانده |
| امضای Release و انتشار Play Store | باقی مانده |

## شرط تأیید

- وجود cron در فایل YAML به معنی اثبات اجرای خودکار نیست؛ حداقل یک run با event=schedule پس از تغییر باید دیده شود.
- سبز بودن Collector تست‌های fixture را نشان می‌دهد؛ تازگی همه منابع باید از source_status و timestamp هر منبع جداگانه بررسی شود.
- وجود سورس Android در ZIP به معنی Build موفق APK نیست؛ Build و تست Android باید در Android Studio انجام شود.
- تبلیغات، پنل و آمار تا پیاده‌سازی واقعی نباید Done معرفی شوند.
