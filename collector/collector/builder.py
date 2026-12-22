"""ساخت و اعتبارسنجی rates.json."""
from datetime import datetime, timezone

SCHEMA_VERSION = 1
UPDATE_INTERVAL_MINUTES = 30
MAX_JUMP = 0.20
EXPECTED_MARKETS = {"kabul", "herat", "dab"}


class ValidationError(Exception):
    pass


def build_payload(raw, now=None):
    now = now or datetime.now(timezone.utc)
    generated_at = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": generated_at,
        "update_interval_minutes": UPDATE_INTERVAL_MINUTES,
        "is_sample": bool(raw.get("is_sample", False)),
        "markets": raw["markets"],
    }
    if raw.get("gold"):
        payload["gold"] = {
            "unit": "gram",
            "currency": "AFN",
            "updated_at": raw["gold"].get("updated_at", generated_at),
            "24k_per_gram": raw["gold"]["24k_per_gram"],
            "18k_per_gram": raw["gold"]["18k_per_gram"],
        }
    return payload


def validate(payload, previous=None):
    markets = payload.get("markets", {})
    if set(markets) != EXPECTED_MARKETS:
        raise ValidationError(f"بازارها باید {sorted(EXPECTED_MARKETS)} باشند، نه {sorted(markets)}")
    previous_index = _index(previous) if previous else {}
    for market, data in markets.items():
        rates = data.get("rates", [])
        if not rates:
            raise ValidationError(f"بازار {market} نرخ ندارد")
        seen = set()
        for rate in rates:
            code, buy, sell = rate["code"], rate["buy"], rate["sell"]
            if code in seen:
                raise ValidationError(f"{market}/{code}: ارز تکراری است")
            seen.add(code)
            if not (isinstance(buy, (int, float)) and isinstance(sell, (int, float))):
                raise ValidationError(f"{market}/{code}: عدد نیست")
            if buy <= 0 or sell <= 0:
                raise ValidationError(f"{market}/{code}: قیمت باید مثبت باشد")
            if sell < buy:
                raise ValidationError(f"{market}/{code}: فروش کمتر از خرید است")
            old = previous_index.get((market, code))
            if old and abs(buy - old) / old > MAX_JUMP:
                raise ValidationError(f"{market}/{code}: تغییر ناگهانی بیش از {int(MAX_JUMP * 100)}٪")

    gold = payload.get("gold")
    if not isinstance(gold, dict):
        raise ValidationError("قیمت طلای ۲۴ و ۱۸ عیار وجود ندارد")
    gold24, gold18 = gold.get("24k_per_gram"), gold.get("18k_per_gram")
    if not isinstance(gold24, (int, float)) or not isinstance(gold18, (int, float)):
        raise ValidationError("قیمت طلا عدد معتبر نیست")
    if gold18 <= 0 or gold24 <= gold18:
        raise ValidationError("قیمت عیار ۲۴ باید مثبت و از عیار ۱۸ بیشتر باشد")
    previous_gold = previous.get("gold", {}) if previous else {}
    old_gold = previous_gold.get("24k_per_gram")
    if old_gold and abs(gold24 - old_gold) / old_gold > MAX_JUMP:
        raise ValidationError("تغییر ناگهانی قیمت طلای ۲۴ عیار بیش از ۲۰٪ است")


def _index(payload):
    out = {}
    for market, data in payload.get("markets", {}).items():
        for rate in data.get("rates", []):
            out[(market, rate["code"])] = rate["buy"]
    return out
