# قرارداد فایل نرخ‌ها — schema نسخه ۲

آدرس GitHub Pages:
https://hussaini021.github.io/afghan_exchange/rates.json

## فیلدهای اصلی
- schema_version: نسخه ساختار؛ فعلاً 2.
- generated_at: زمان ساخت فایل Collector به UTC، نه زمان انتشار نرخ بازار.
- update_interval_minutes: مقدار 30.
- is_sample: داده آزمایشی است یا واقعی؛ اگر true باشد نباید به عنوان نرخ زنده نمایش داده شود.
- markets.kabul، markets.herat، markets.dab: فهرست نرخ‌ها و وضعیت هر بازار.
- هر نرخ: code، buy، sell؛ نرخ‌ها به AFN و برای یک واحد ارز هستند.
- markets.kabul.source_updated_at: زمان انتشار اعلام‌شده در صفحه کابل.
- gold: خلاصه سازگاری شامل 24k_per_gram و 18k_per_gram.
- precious_metals.gold و precious_metals.silver: لیست جزئی فلزات.
- source_errors: خطاهای منابع در آخرین اجرای Collector.

## قالب نمونه
    {
      "schema_version": 2,
      "generated_at": "2026-12-23T10:00:00Z",
      "update_interval_minutes": 30,
      "is_sample": false,
      "markets": {
        "kabul": {
          "source_status": "live",
          "source_updated_at": "2026-12-23T14:00:00+04:30",
          "rates": [{"code": "USD", "buy": 67.45, "sell": 67.50}]
        },
        "herat": {"source_status": "stale", "rates": []},
        "dab": {"source_status": "live", "rates": []}
      },
      "gold": {
        "currency": "AFN",
        "unit": "gram",
        "updated_at": "2026-12-23T14:00:00+04:30",
        "24k_per_gram": 7688.58,
        "18k_per_gram": 5766.43
      },
      "precious_metals": {
        "gold": {
          "source_status": "live",
          "updated_at": "2026-12-23T14:00:00+04:30",
          "unit": "gram",
          "currency": "AFN",
          "items": [
            {"code":"GOLD_24K","karat":24,"purity":1.0,"unit":"gram","price_afn":7688.58}
          ]
        },
        "silver": {
          "source_status": "live",
          "updated_at": "2026-12-23T14:00:00+04:30",
          "unit": "gram",
          "currency": "AFN",
          "items": [
            {"code":"SILVER_999","purity":999,"unit":"gram","price_afn":88.35}
          ]
        }
      },
      "source_errors": []
    }

اعداد و زمان‌های نمونه بالا صرفاً ساختاری‌اند و نرخ زنده نیستند.

## واحدها
- همه نرخ‌های ارزی به AFN برای یک واحد ارز هستند.
- در جدول کابل PKR، INR و JPY برای 1000 واحد و تومان برای 1,000,000 واحد اعلام می‌شوند؛ Collector تقسیم لازم را انجام می‌دهد.
- طلا: 24K، 22K، 21K، 18K، 14K، 12K، 10K؛ قیمت هر گرم.
- نقره: خلوص 999، 958، 925، 875، 800، 585؛ قیمت هر گرم.
- ounce_price_afn قیمت اونس است، نه قیمت گرم.

## وضعیت منبع
- live: دریافت تازه معتبر.
- partial: بخشی تازه و برخی ردیف‌ها از cache حفظ شده.
- stale: درخواست تازه شکست خورده و نرخ قبلی نگه داشته شده.
- unavailable: نرخ معتبر موجود نیست.
- sample: داده آزمایشی.

## زمان‌ها را با هم اشتباه نکن
- generated_at: زمان ساخت JSON.
- markets.kabul.source_updated_at: زمان اعلام نرخ از منبع کابل.
- precious_metals.gold.updated_at: زمان اعلام نرخ از منبع طلا.
- precious_metals.silver.updated_at: زمان اعلام نرخ از منبع نقره.
- last_checked_at، last_downloaded_at و last_direct_success_at در حافظه محلی Android ذخیره می‌شوند و بخشی از JSON سرور نیستند.

## قواعد اعتبارسنجی و سازگاری
1. buy و sell باید مثبت باشند و sell >= buy باشد.
2. کد تکراری پذیرفته نشود.
3. جهش بالاتر از 20 درصد مشکوک است؛ مقدار قبلی را نگه دار.
4. خطای یک منبع نباید منابع دیگر را متوقف کند.
5. صفحه ناقص باید وضعیت partial/stale بگیرد و ردیف معتبر قبلی را حذف نکند.
6. نوشتن فایل اتمیک باشد.
7. is_sample=true هرگز به کاربر نرخ واقعی معرفی نشود.
8. تغییر schema باید در Collector و مصرف‌کننده Android به‌صورت هماهنگ و backward-compatible انجام شود.
