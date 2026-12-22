"""ساخت و اعتبارسنجی فایل rates.json."""
from datetime import datetime, timezone

SCHEMA_VERSION = 2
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
        payload["gold"] = raw["gold"]
    if raw.get("precious_metals"):
        payload["precious_metals"] = raw["precious_metals"]
    if raw.get("source_errors"):
        payload["source_errors"] = raw["source_errors"][:20]
    return payload


def validate(payload, previous=None):
    if payload.get("schema_version") not in (1, SCHEMA_VERSION):
        raise ValidationError("نسخه ساختار نرخ نامعتبر است")
    markets = payload.get("markets", {})
    if set(markets) != EXPECTED_MARKETS:
        raise ValidationError(f"بازارها باید {sorted(EXPECTED_MARKETS)} باشند، نه {sorted(markets)}")
    previous_index = _index(previous) if previous else {}
    for market, data in markets.items():
        rates = data.get("rates", [])
        if not isinstance(rates, list):
            raise ValidationError(f"بازار {market}: فهرست نرخ‌ها نامعتبر است")
        seen = set()
        for rate in rates:
            code, buy, sell = rate["code"], rate["buy"], rate["sell"]
            if code in seen:
                raise ValidationError(f"{market}/{code}: ارز تکراری است")
            seen.add(code)
            if not (isinstance(buy, (int, float)) and isinstance(sell, (int, float))):
                raise ValidationError(f"{market}/{code}: نرخ عددی نیست")
            if buy <= 0 or sell <= 0:
                raise ValidationError(f"{market}/{code}: قیمت باید مثبت باشد")
            if sell < buy:
                raise ValidationError(f"{market}/{code}: فروش کمتر از خرید است")
            old = previous_index.get((market, code))
            if old and abs(buy - old) / old > MAX_JUMP:
                raise ValidationError(f"{market}/{code}: تغییر ناگهانی بیش از {int(MAX_JUMP * 100)}٪ است")

    metals = payload.get("precious_metals", {})
    if metals and not isinstance(metals, dict):
        raise ValidationError("ساختار فلزات گران‌بها نامعتبر است")
    for metal_name, metal in metals.items():
        seen = set()
        for item in metal.get("items", []):
            code, price = item.get("code"), item.get("price_afn")
            if not code or code in seen:
                raise ValidationError(f"{metal_name}: کد فلز تکراری/خالی است")
            seen.add(code)
            if not isinstance(price, (int, float)) or price <= 0:
                raise ValidationError(f"{metal_name}/{code}: قیمت فلز نامعتبر است")

    gold = payload.get("gold")
    if gold:
        gold24, gold18 = gold.get("24k_per_gram"), gold.get("18k_per_gram")
        if not isinstance(gold24, (int, float)) or not isinstance(gold18, (int, float)):
            raise ValidationError("قیمت طلای ۲۴ و ۱۸ عیار عدد معتبر نیست")
        if gold18 <= 0 or gold24 <= gold18:
            raise ValidationError("قیمت طلای ۲۴ عیار باید از ۱۸ عیار بیشتر باشد")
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
