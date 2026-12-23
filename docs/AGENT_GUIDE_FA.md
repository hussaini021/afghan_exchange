# راهنمای فنی Afghan Exchange برای ایجنت‌ها

آخرین بازبینی: ۲۳ دسامبر ۲۰۲۶  
مخزن آنلاین: hussaini021/afghan_exchange  
شاخه اصلی: main  
نسخه قرارداد داده: schema_version=2  
مرجع این سند: کد و Workflow موجود در همین مخزن، همراه با مشخصات بسته کامل Android Studio که جداگانه نگهداری می‌شود.

## ۰. مرز مخزن را اشتباه نگیر

درخت مخزن آنلاین فعلی شامل فایل‌های زیر است:
- .github/workflows/rates.yml
- collector/collector/builder.py
- collector/collector/main.py
- collector/collector/sources.py
- collector/tests/
- collector/public/rates.json
- README و مستندات

در این مخزن فعلاً پوشه app، سورس Java/XML، settings.gradle و Gradle wrapper اندروید وجود ندارد. بسته کامل Android Studio به‌صورت ZIP جدا تحویل صاحب پروژه شده و مسیر سورس Android در آن app/src/main/java/com/murtazahussaini/afghanexchange/ است.

اگر وظیفه مربوط به UI، Activity، Fragment، WorkManager یا محاسبه تبدیل است، باید فایل‌های بسته کامل Android Studio در اختیار ایجنت قرار گیرد. فایل یا مسیر فرضی Android در این مخزن نساز و کل پروژه Android را بدون تأیید صاحب پروژه به مخزن داده منتقل نکن.

## ۱. هدف و معماری محصول

Afghan Exchange نرخ خرید و فروش ارز در بازارهای افغانستان، تبدیل ارز، قیمت طلا و نقره را نمایش می‌دهد. Android سه زبان دری، پشتو و انگلیسی دارد و باید در حالت آفلاین آخرین داده معتبر را نشان دهد.

معماری دو مسیر داده دارد:

1. مسیر مرکزی: صفحه‌های عمومی وب ← Collector پایتون در GitHub Actions ← فایل rates.json ← GitHub Pages.
2. مسیر مستقیم Android: هر نصب اپ، صفحه‌های عمومی کابل/طلا/نقره را در پس‌زمینه می‌خواند؛ سپس GitHub Pages را برای تکمیل هرات و د افغانستان بانک بررسی می‌کند.

در Android اصل cache-first است: داده ذخیره‌شده فوراً به UI داده می‌شود و شبکه در WorkManager اجرا می‌شود. داده مستقیم محلی با timestamp جدیدتر نباید توسط JSON قدیمی GitHub جایگزین شود.

## ۲. زمان‌بندی خودکار GitHub

Workflow در .github/workflows/rates.yml قرار دارد و در مخزن فعال است. تنظیم فعلی:

    on:
      schedule:
        - cron: "7,37 * * * *"
          timezone: "Asia/Kabul"
      workflow_dispatch:

این زمان‌بندی هر روز، تمام ساعات شبانه‌روز، در دقیقه‌های 07 و 37 اجرا را درخواست می‌کند؛ یعنی تقریباً هر ۳۰ دقیقه به وقت کابل. workflow_dispatch فقط برای آزمایش دستی است و کار عادی نباید به کلیک کاربر وابسته باشد.

ترتیب Workflow:
1. checkout شاخه پیش‌فرض main.
2. آماده‌کردن Python 3.12.
3. اجرای تست آفلاین: python -m unittest discover -s tests -v
4. اجرای Collector: python -m collector.main --out public با RATE_SOURCE=real (پیش‌فرض Workflow).
5. پیش از دریافت نرخ، آخرین rates.json منتشرشده از GitHub Pages به collector/public/rates.json بازیابی می‌شود تا cache معتبر قبلی بین اجراها حفظ شود.
6. Collector داده تازه را با cache قبلی merge می‌کند؛ سپس پوشه collector/public مستقیماً به GitHub Pages deploy می‌شود. اجرای زمان‌بندی‌شده نباید برای هر نرخ یک Commit به main بسازد.

GitHub زمان اجرای دقیق را تضمین نمی‌کند. ممکن است schedule با بار زیاد با تأخیر اجرا شود یا اجرا حذف شود. Workflow باید روی شاخه پیش‌فرض موجود و فعال باشد. مخزن عمومی پس از ۶۰ روز بی‌فعالیتی ممکن است schedule را خودکار غیرفعال کند. اگر manual اجرا می‌شود اما schedule متوقف است، وضعیت workflow، شاخه پیش‌فرض، فعالیت مخزن و actor مرتبط با زمان‌بندی را بررسی کن.

تغییر Cron اکنون commit شده و Workflow active گزارش شده است؛ اما فقط پس از دیدن یک run جدید با event=schedule می‌توان گفت زمان‌بندی جدید در عمل هم اجرا شده است.

## ۳. منابع داده و واحدها

| بخش | منبع | روش |
|---|---|---|
| کابل | https://alanchand.com/currencies-price/kabul | جدول HTML عمومی؛ ۲۱ ارز |
| هرات | https://sarafi.af/ | صفحات مجزای ارز؛ انتخاب نرخ بازار خراسان |
| بانک مرکزی | https://dab.gov.af/dr/exchange-rates | جدول عمومی دری |
| طلا | https://www.exchangerates247.com/fa/currency-converter/XAU/AFN/ | HTML جدول XAU/AFN |
| نقره | https://www.exchangerates247.com/fa/currency-converter/XAG/AFN/ | HTML جدول XAG/AFN |

از API پولی یا API key استفاده نکن. HTML عمومی ممکن است تغییر کند و سیاست دسترسی وب‌سایت‌ها ممکن است استفاده خودکار را محدود کند. CAPTCHA، ورود کاربر، robots یا محدودیت دسترسی را دور نزن. در صورت منع دسترسی، خطا را گزارش کن و نرخ قبلی را نگه دار.

### کابل: مقیاس نرخ‌ها

کدهای اصلی:
USD, EUR, PKR, IRT, AED, SAR, GBP, TRY, INR, CNY, CAD, AUD, CHF, SEK, NOK, DKK, RUB, KWD, QAR, BHD, JPY

در جدول منبع PKR، INR و JPY برای ۱۰۰۰ واحد و IRT/Toman برای ۱٬۰۰۰٬۰۰۰ واحد بیان می‌شود. Collector آن را تقسیم می‌کند تا buy/sell در JSON برای یک واحد ارز باشد. هنگام تغییر mapping یا divisor حتماً test fixture و test scale اضافه/به‌روز کن.

### فلزات

طلا: 24K, 22K, 21K, 18K, 14K, 12K, 10K.  
نقره: خلوص 999, 958, 925, 875, 800, 585.  
قیمت‌ها AFN به ازای هر گرم‌اند. ounce_price_afn قیمت اونس است و نباید به عنوان قیمت یک گرم نمایش داده شود.

## ۴. Collector و فایل‌ها

ساختار فعلی:

    collector/
      collector/
        builder.py
        main.py
        sources.py
      public/
        rates.json
      tests/
        test_collector.py
        test_real_source.py

builder.py:
- schema نسخه ۲ را تولید می‌کند.
- update_interval_minutes برابر ۳۰ است.
- MAX_JUMP برابر ۰.۲۰ (۲۰ درصد) است.
- بازارهای اجباری kabul، herat و dab هستند.
- نرخ باید عددی و مثبت باشد و sell نباید از buy کمتر باشد.
- کد تکراری یا قیمت فلز نامعتبر رد می‌شود.

sources.py:
- parse_alanchand_kabul: خواندن جدول کابل.
- parse_gold247: خواندن همه عیارهای طلا و اونس.
- parse_silver247: خواندن خلوص‌های نقره و اونس.
- parse_dab: جدول رسمی؛ نبود ردیف USD یعنی منبع معتبر شناخته نمی‌شود.
- parse_sarafi: استخراج نرخ بازار خراسان از صفحه هر ارز.
- RealSource._fetch_page: هر صفحه را تا ۳ بار با timeout محدود و backoff می‌خواند.
- _fresh_market و _fresh_metal: شکست هر منبع مستقل است.
- _merge_rates و _merge_metal: ردیف ناقص یا جهشی را با نرخ قبلی معتبر ادغام می‌کنند.
- MockSource: صرفاً تست؛ داده mock نباید در انتشار واقعی مصرف شود.

main.py:
- اگر فایل قبلی معتبر باشد، ابتدا آن را می‌خواند.
- منبع از --source یا RATE_SOURCE تعیین می‌شود.
- دقت کن پیش‌فرض CLI در نبود هر دو mock است؛ Workflow به‌صورت صریح RATE_SOURCE=real تنظیم می‌کند.
- فایل جدید را در فایل موقت می‌نویسد، fsync می‌کند و با os.replace اتمیک جایگزین می‌کند.
- اگر هیچ منبعی داده واقعی ندهد و cache معتبر وجود نداشته باشد، خطا می‌دهد و فایل قبلی را پاک نمی‌کند.

## ۵. قرارداد rates.json نسخه ۲

آدرس:
https://hussaini021.github.io/afghan_exchange/rates.json

فیلدهای کلیدی:
- schema_version: مقدار ۲.
- generated_at: زمان ساخت JSON به UTC؛ زمان انتشار نرخ بازار نیست.
- update_interval_minutes: مقدار ۳۰.
- is_sample: اگر true باشد داده آزمایشی است و نباید واقعی نمایش داده شود.
- markets.kabul / markets.herat / markets.dab: شامل rates و وضعیت منبع.
- هر ردیف نرخ: code، buy، sell.
- markets.kabul.source_updated_at: timestamp اعلام‌شده از صفحه کابل.
- gold: خلاصه سازگاری قدیمی شامل قیمت 24K و 18K.
- precious_metals.gold: فهرست عیارها، قیمت هر گرم، اونس و updated_at.
- precious_metals.silver: فهرست خلوص‌ها، قیمت هر گرم، اونس و updated_at.
- source_errors: فهرست خطاهای منابع.

وضعیت منبع:
- live: دریافت و اعتبارسنجی تازه موفق.
- partial: بخشی از داده جدید و برخی ردیف‌ها حفظ‌شده از cache.
- stale: درخواست جدید شکست خورده و داده قدیمی حفظ شده.
- unavailable: داده معتبر جدید یا قبلی وجود ندارد.
- sample: داده آزمایشی.

معانی زمان‌ها:
- generated_at = زمان ساخت فایل.
- markets.kabul.source_updated_at = زمان انتشار نرخ کابل.
- precious_metals.gold.updated_at = زمان انتشار صفحه طلا.
- precious_metals.silver.updated_at = زمان انتشار صفحه نقره.
- last_checked_at، last_downloaded_at و last_direct_success_at در Android SharedPreferences هستند و جزو قرارداد JSON نیستند.

هرگز صرفاً با HTTP 200 یا جدیدبودن generated_at نتیجه نگیر نرخ بازار جدید است. زمان منبع را مقایسه کن.

## ۶. منطق Android در بسته جداگانه

این توضیح بر اساس سورس بسته کامل Android Studio است؛ سورس آن فعلاً در مخزن آنلاین نیست.

کلاس‌های مهم:
- AfghanExchangeApp: ثبت زمان‌بندی دوره‌ای WorkManager.
- RatesSyncScheduler: PeriodicWork هر ۳۰ دقیقه با NetworkType.CONNECTED؛ کار فوری خودکار و دستی نام‌های یکتا و جدا دارند.
- RatesSyncWorker: اجرای Repository و انتشار نتیجه برای UI.
- DirectPublicRatesSource: Jsoup و پارس صفحه کابل/طلا/نقره؛ سه منبع موازی؛ حداکثر ۳ تلاش هر URL، timeout حدود ۱۲ ثانیه و deadline کلی ۴۵ ثانیه.
- Alanchand: ابتدا تاریخ زیر ساعت سطر USD را بررسی کن؛ اگر آن تاریخ نبود، تاریخ صریح پس از ساعت در همان بلوک قابل‌مشاهدهٔ «آخرین به‌روزرسانی» را بخوان؛ و اگر هیچ‌کدام نبود، تاریخ تیتر «نرخ اسعار امروز» را به ساعت همان نرخ وصل کن. تاریخ EUR/PKR و ردیف‌های دیگر به USD تعمیم داده نشود. پیش از پارس script/style/noscript حذف شود.
- پارسر کابل ساعت را از متن قابل‌مشاهدهٔ خط به‌روزرسانی می‌گیرد و تاریخ را با اولویت USD row، سپس همان بلوک update و در آخر تیتر امروز تعیین می‌کند؛ هرگز تاریخ ارز دیگری را به USD تعمیم نده.
- حداکثر عمر نرخ منتشرشده کابل ۲۴ ساعت است؛ بررسی مستقیم همچنان هر ۳۰ دقیقه انجام می‌شود.
- RatesRepository: کش محلی، دریافت GitHub Pages، ETag، cache-buster برای دستی، ادغام timestamp-aware و نوشتن اتمیک.
- MainActivity: هنگام onStart اگر کهنه باشد sync فوری درخواست می‌کند؛ با برگشت شبکه نیز بررسی می‌کند.
- SettingsFragment: دکمه sync دستی و مشاهده WorkInfo.

رفتار:
1. فایل کش در filesDir/rates.json ابتدا خوانده و نمایش داده می‌شود.
2. WorkManager در پس‌زمینه منابع مستقیم را بررسی می‌کند.
3. اگر منبع مستقیم زمان تازه و معتبر داشته باشد، در کش ذخیره می‌شود.
4. GitHub Pages برای تکمیل هرات/DAB دریافت می‌شود.
5. داده محلی با timestamp جدیدتر باید حفظ شود.
6. هنگام آفلاین بودن cache باقی می‌ماند؛ WorkManager با constraint شبکه کار را تا اتصال نگه می‌دارد و سپس تلاش می‌کند.
7. sync دستی force=true است؛ فاصله زمانی عادی و ETag را دور می‌زند.

آستانه‌های فعلی Repository:
- Kabul: ۲۴ ساعت؛ این آستانه فقط وضعیت «کهنه» را تعیین می‌کند، نه زمان اجرای WorkManager.
- Gold: ۹۰ دقیقه.
- Silver: ۹۰ دقیقه.
- تلاش مستقیم عادی: ۳۰ دقیقه.
- بعد از شکست مستقیم: تلاش دوباره پس از حدود ۱۰ دقیقه.
این‌ها سیاست stale/fallback هستند؛ تضمین زمان اجرای دقیق نیستند.

WorkManager ممکن است به علت Doze، باتری یا سیاست سازنده گوشی دیر اجرا شود. Force Stop نیز می‌تواند کار پس‌زمینه را تا بازشدن دوباره اپ متوقف کند. CONNECTED به معنی دسترسی تضمینی به دامنه مقصد نیست.

## ۷. تست و اجرا

تست آفلاین Collector:

    cd collector
    python -m unittest discover -s tests -v

ساخت JSON آزمایشی:

    python -m collector.main --out public --source mock

اجرای واقعی با اینترنت:

    python -m collector.main --out public --source real

در Windows PowerShell:

    $env:RATE_SOURCE = 'real'
    python -m collector.main --out public

در Android، از ریشه بسته کامل:

    .\gradlew.bat testDebugUnitTest assembleDebug

APK debug معمولاً در app/build/outputs/apk/debug/app-debug.apk ساخته می‌شود. وجود فایل‌های test به معنی اجرای موفق تست‌ها نیست. تست Android باید در Android Studio با SDK مناسب اجرا و روی گوشی واقعی تأیید شود.

در بستهٔ محلی Android/Collector، ۳۳ تست آفلاین اجرا شده است. در مخزن آنلاین CI، آخرین Run #40 تعداد ۳۰ تست را با موفقیت گذرانده است. این تست‌ها با HTML fixture اجرا می‌شوند و به سایت زنده وابسته نیستند؛ سبز بودن تست، دسترسی زنده همه منابع را ثابت نمی‌کند.

## ۸. عیب‌یابی مرحله‌به‌مرحله

### زمان‌بندی GitHub اجرا نمی‌شود
- مطمئن شو Workflow در main و در شاخه پیش‌فرض است.
- workflow state باید active باشد.
- runهای event=schedule را از workflow_dispatch جدا کن.
- آخرین commit تغییر cron را ببین.
- بی‌فعالیتی ۶۰ روزه repo عمومی و actor schedule را بررسی کن.
- یک اجرای دستی موفق به معنی سالم‌بودن schedule نیست.
- GitHub ممکن است schedule را عقب بیندازد یا حذف کند.

### Workflow قرمز و Collector timeout
- log مرحله Collect را باز کن و نام منبع را پیدا کن.
- بررسی کن کدام منبع timeout شده است؛ سبز بودن تست offline برای شبکه دلیل نیست.
- status هر بازار/فلز و source_errors را در JSON بخوان.
- retry محدود و استقلال منابع را حفظ کن؛ تمام validation را خاموش نکن.

### Workflow سبز است اما قیمت قدیمی است
- generated_at را با source_updated_at و updated_at فلزها مقایسه کن.
- source_status را بررسی کن.
- ممکن است صفحه پاسخ داده ولی قیمت یا timestamp آن تغییر نکرده باشد.
- وضعیت سبز به تنهایی freshness همه منابع را اثبات نمی‌کند.

### اپ با اینترنت هم sync نمی‌شود
- وضعیت WorkInfo در Settings را بررسی کن: ENQUEUED/ BLOCKED، RUNNING، SUCCEEDED یا FAILED.
- last_direct_error را بخوان.
- مجوزهای INTERNET و ACCESS_NETWORK_STATE در Manifest بررسی شوند.
- اتصال شبکه با دسترسی به سایت مقصد یکسان نیست.
- محدودیت باتری، Data Saver و Force Stop را بررسی کن.
- cache را پاک نکن مگر علت و اثر آن روشن باشد.

### نرخ مستقیم با JSON قدیمی overwrite می‌شود
- mergeServerWithNewerLocalSources در RatesRepository را بررسی کن.
- timestampهای ISO-8601 و offset را درست parse کن.
- زمان خالی را تازه فرض نکن.
- خلاصه gold باید با جدول precious_metals.gold هماهنگ باشد.

### ردیف ارز/فلز ناپدید شده
- متن HTML fixture، alias و selector پارسر را بررسی کن.
- scale ارزهای هزار واحدی و تومان را تغییر نده مگر با مدرک و تست.
- مقدار قبلی را حفظ و partial/stale ثبت کن.

## ۹. قواعدی که ایجنت نباید بشکند

1. قبل از تغییر، نسخه فعلی فایل و آخرین log را بخوان.
2. مخزن Backend و بسته Android را جدا تشخیص بده.
3. تغییر schema را همزمان در Collector، قرارداد JSON و Android consumer هماهنگ کن.
4. تست Parser را با HTML fixture آفلاین بنویس.
5. خرابی یک منبع را از منابع دیگر مستقل نگه دار.
6. نرخ قبلی معتبر را در قطعی یا HTML ناقص حذف نکن.
7. source timestamp را از generated_at و timestamp محلی گوشی جدا نگه دار.
8. API پولی، token یا endpoint حدسی اضافه نکن.
9. CAPTCHA یا محدودیت دسترسی سایت را دور نزن.
10. Java/XML را حفظ کن؛ Kotlin/Compose اضافه نکن مگر با درخواست صاحب پروژه.
11. applicationId و آدرس Pages را بی‌دلیل تغییر نده.
12. هیچ secret داخل source، JSON عمومی، log یا APK نگذار.
13. تست اجرا نشده یا Build نشده را موفق گزارش نکن.
14. زمان اجرای دقیق ثانیه‌ای برای GitHub یا Android وعده نده.
15. بعد از تغییر، فایل‌های تغییرکرده، دستور تست، نتیجه واقعی و موارد تأییدنشده را گزارش کن.

## ۱۰. وضعیت فعلی و موارد باقی‌مانده

پیاده‌سازی شده:
- Python Collector و parserهای کابل، هرات، DAB، طلا و نقره.
- تست‌های آفلاین و JSON نسخه ۲.
- GitHub Actions و Pages.
- زمان‌بندی Cron تمام‌روزه در 07 و 37 دقیقه کابل.
- در بسته کامل Android: Java/XML، Home/Currencies/Converter/Settings، سه زبان، کش، WorkManager، direct HTML کابل/طلا/نقره و GitHub fallback برای هرات/DAB.

نیازمند تأیید:
1. یک یا چند اجرای زمان‌بندی‌شده جدید با event=schedule پس از commit Cron تازه.
2. پایداری زنده منابع در بازه ۲۴ تا ۷۲ ساعت و وضعیت source_status.
3. Build نهایی Android و اجرای Unit Tests در Android Studio.
4. تست گوشی واقعی: آفلاین/آنلاین، بازگشت شبکه، sync دستی، قیمت‌ها، زبان‌ها و تبدیل ارز.
5. راه مستقیم مجاز و قابل اتکا برای هرات و DAB در هر دستگاه، در صورت نیاز به حذف وابستگی مرکزی آن دو بازار.

هنوز پیاده‌سازی کامل نشده:
- شبکه تبلیغاتی Afghan Ads Network و پخش/مدیریت کمپین.
- پنل مدیریت و آپلود رسانه.
- آمار، گزارش مالی و ضدتقلب.
- امضای release، R8، سیاست حریم خصوصی و انتشار Play Store.

## ۱۱. قالب گزارش به صاحب پروژه

به زبان دری ساده گزارش بده:
1. مشکل چه بود؟
2. علت فنی در کدام فایل/مرحله بود؟
3. چه فایل‌هایی تغییر کرد؟
4. چه تستی واقعاً اجرا شد و نتیجه چه بود؟
5. چه چیزی هنوز تأیید نشده؟
6. صاحب پروژه دقیقاً چه کاری باید انجام دهد؟

از اطمینان بی‌پایه، عبارت «کاملاً حل شد» بدون تست و وعده اجرای دقیق cron خودداری کن.
