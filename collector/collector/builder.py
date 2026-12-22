"""ساخت و اعتبارسنجی rates.json."""
from datetime import datetime, timezone

SCHEMA_VERSION = 1
UPDATE_INTERVAL_MINUTES = 30
MAX_JUMP = 0.20  # بیشتر از ۲۰٪ تغییر ناگهانی = مشکوک، منتشر نمی‌شود
EXPECTED_MARKETS = {"kabul", "herat", "dab"}


class ValidationError(Exception):
    pass


def build_payload(raw, now=None):
    now = now or datetime.now(timezone.utc)
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "update_interval_minutes": UPDATE_INTERVAL_MINUTES,
        "is_sample": bool(raw.get("is_sample", False)),
        "markets": raw["markets"],
    }


def validate(payload, previous=None):
    markets = payload.get("markets", {})
    if set(markets) != EXPECTED_MARKETS:
        raise ValidationError(f"بازارها باید {sorted(EXPECTED_MARKETS)} باشند، نه {sorted(markets)}")
    # اگر نرخ قبلی آزمایشی (ساختگی) بود، مقایسه جهش بی‌معنی است
    prev_index = _index(previous) if previous and not previous.get("is_sample") else {}
    for market, data in markets.items():
        rates = data.get("rates", [])
        if not rates:
            raise ValidationError(f"بازار {market} نرخ ندارد")
        for r in rates:
            code, buy, sell = r["code"], r["buy"], r["sell"]
            if not (isinstance(buy, (int, float)) and isinstance(sell, (int, float))):
                raise ValidationError(f"{market}/{code}: عدد نیست")
            if buy <= 0 or sell <= 0:
                raise ValidationError(f"{market}/{code}: قیمت باید مثبت باشد")
            if sell < buy:
                raise ValidationError(f"{market}/{code}: فروش کمتر از خرید است")
            old = prev_index.get((market, code))
            if old and abs(buy - old) / old > MAX_JUMP:
                raise ValidationError(f"{market}/{code}: تغییر ناگهانی بیش از {int(MAX_JUMP*100)}٪")


def _index(payload):
    out = {}
    for market, data in payload.get("markets", {}).items():
        for r in data.get("rates", []):
            out[(market, r["code"])] = r["buy"]
    return out
