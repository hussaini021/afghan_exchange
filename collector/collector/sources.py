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


import os
import urllib.request
from html.parser import HTMLParser

NAMES = {
    "دالر آمریکا": ("USD", 1), "یورو": ("EUR", 1), "پوند انگلیس": ("GBP", 1),
    "درهم امارات": ("AED", 1), "ریال سعودی": ("SAR", 1), "لیر ترکیه": ("TRY", 1),
    "هزار کلدار پاکستان": ("PKR", 1000), "هزار روپیه هند": ("INR", 1000),
}
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٫٬،", "0123456789..,")


def _clean(s):
    return " ".join(s.replace("\u200c", " ").replace("ٔ", "").replace("\u06c0", "").split())


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self._row, self._cell = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = ""

    def handle_data(self, data):
        if self._cell is not None:
            self._cell += data

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append(_clean(self._cell))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None


def parse_rates(html):
    """جدول HTML (نام ارز | خرید | فروش) را به فهرست نرخ تبدیل می‌کند."""
    p = _Rows()
    p.feed(html)
    out = {}
    for row in p.rows:
        if len(row) < 3 or row[0] not in NAMES:
            continue
        code, div = NAMES[row[0]]
        try:
            buy = float(row[1].translate(_DIGITS).replace(",", "")) / div
            sell = float(row[2].translate(_DIGITS).replace(",", "")) / div
        except ValueError:
            continue
        digits = 4 if buy < 1 else 2
        out[code] = {"code": code, "buy": round(buy, 4), "sell": round(sell, 4)} if digits == 4 else \
            {"code": code, "buy": round(buy, 4), "sell": round(sell, 4)}
    return list(out.values())


class RealSource:
    """آدرس‌ها فقط از متغیرهای GitHub می‌آیند: RATE_URL_KABUL / _HERAT / _DAB."""

    def fetch(self):
        markets = {}
        for m in ("kabul", "herat", "dab"):
            url = os.environ.get(f"RATE_URL_{m.upper()}")
            rates = []
            if url:
                req = urllib.request.Request(url, headers={"User-Agent": "AfghanExchangeBot/1.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    rates = parse_rates(r.read().decode("utf-8", "replace"))
                if not rates:
                    raise SourceNotConfigured(f"جدول نرخ برای {m} پیدا نشد")
            markets[m] = {"rates": rates}
        if not markets["kabul"]["rates"]:
            raise SourceNotConfigured("RATE_URL_KABUL تنظیم نشده است")
        return {"markets": markets, "is_sample": False}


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
