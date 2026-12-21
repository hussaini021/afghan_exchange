"""منابع نرخ. فقط یک منبع «آزمایشی» فعال است.

منبع واقعی (Sarafi.af) هنوز تأیید نشده؛ هیچ URL حدسی در اینجا نیست.
وقتی API رسمی تأیید شد، فقط کلاس RealSource را کامل می‌کنیم.
"""
import hashlib
from datetime import datetime, timezone

# کد ارز -> (قیمت پایه خرید به افغانی، قیمت پایه فروش) — فقط برای آزمایش
SAMPLE_BASE = {
    "USD": (68.0, 68.6),
    "EUR": (74.0, 75.0),
    "GBP": (86.0, 87.2),
    "PKR": (0.24, 0.25),
    "AED": (18.5, 18.8),
    "SAR": (18.1, 18.4),
    "INR": (0.80, 0.83),
    "TRY": (1.95, 2.05),
}
# بازار -> ضریب کوچک برای اینکه سه بازار کمی با هم فرق داشته باشند
MARKET_FACTOR = {"kabul": 1.000, "herat": 0.998, "dab": 1.004}


class SourceNotConfigured(Exception):
    pass


class RealSource:
    """جای منبع واقعی. تا تأیید API رسمی، عمداً خطا می‌دهد."""

    def fetch(self):
        raise SourceNotConfigured(
            "منبع واقعی هنوز تنظیم نشده است. RATE_SOURCE=mock را بگذارید."
        )


class MockSource:
    """داده آزمایشی ثابت‌شونده: هر نیم‌ساعت کمی تغییر می‌کند (بدون random واقعی)."""

    def __init__(self, now=None):
        self.now = now or datetime.now(timezone.utc)

    def _jitter(self, key):
        slot = self.now.strftime("%Y-%m-%d-%H") + ("a" if self.now.minute < 30 else "b")
        h = hashlib.sha256(f"{slot}:{key}".encode()).digest()[0]
        return 1 + ((h / 255.0) - 0.5) * 0.01  # حداکثر ±۰.۵٪

    def fetch(self):
        markets = {}
        for market, factor in MARKET_FACTOR.items():
            rates = []
            for code, (buy, sell) in SAMPLE_BASE.items():
                j = self._jitter(f"{market}:{code}")
                b = buy * factor * j
                s = sell * factor * j
                digits = 4 if b < 1 else 2
                rates.append({"code": code, "buy": round(b, digits), "sell": round(s, digits)})
            markets[market] = {"rates": rates}
        return {"markets": markets, "is_sample": True}


def get_source(name):
    if name == "mock":
        return MockSource()
    if name == "real":
        return RealSource()
    raise ValueError(f"RATE_SOURCE نامعتبر: {name}")
