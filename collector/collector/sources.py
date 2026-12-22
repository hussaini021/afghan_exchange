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


import html as _html
import os
import re
import time
import urllib.request
from html.parser import HTMLParser

SARAFI = "https://sarafi.af/fa/exchange-rates/{market}/{code}-AFN"
DAB_URL = "https://dab.gov.af/dr/exchange-rates"
SARAFI_CODES = ["USD", "EUR", "GBP", "PKR", "AED", "SAR", "INR", "TRY"]
PER_THOUSAND = {"PKR", "INR"}  # سرافی این دو را برای هزار واحد می‌دهد
_DAB_RAW = {
    "دالرامریکایی": "USD", "یورو": "EUR", "پوند استرلنگ": "GBP", "فرانک سویس": "CHF",
    "روپیه هندی": "INR", "روپیه پاکستانی": "PKR", "یووان چینایی": "CNY",
    "درهم امارات": "AED", "ریال سعودی": "SAR",
}
DAB_NAMES = {k.replace(" ", ""): v for k, v in _DAB_RAW.items()}
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٫٬،", "0123456789..,")


def _clean(s):
    return " ".join(_html.unescape(s).replace("\u200c", " ").split())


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


def _num(s):
    return float(s.translate(_DIGITS).replace(",", ""))


def parse_dab(html):
    """جدول رسمی د افغانستان بانک: ستون‌ها نام | فروش نقده | خرید نقده | ... فقط اولین جدول."""
    p = _Rows()
    p.feed(html)
    out = {}
    for row in p.rows:
        code = DAB_NAMES.get(row[0].replace(" ", "")) if len(row) >= 3 else None
        if not code or code in out:
            continue
        try:
            sell, buy = _num(row[1]), _num(row[2])
        except ValueError:
            continue
        out[code] = {"code": code, "buy": buy, "sell": sell}
    return list(out.values())


def parse_sarafi(html, code):
    """صفحه یک ارز در sarafi.af -> {'kabul': (buy, sell), 'herat': (buy, sell)}."""
    text = _clean(re.sub(r"<[^>]+>", " ", html)).translate(_DIGITS)
    div = 1000 if code in PER_THOUSAND else 1
    res = {}
    m = re.search(r"خرید\s+([\d.]+)\s+فروش\s+([\d.]+)", text)
    if m:
        res["kabul"] = (float(m[1]) / div, float(m[2]) / div)
    m = re.search(r"مارکیت خراسان مارکیت\s+([\d.]+)\s+([\d.]+)", text)
    if m:
        res["herat"] = (float(m[1]) / div, float(m[2]) / div)
    return res


def _http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "AfghanExchangeBot/1.0 (rates collector)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


class RealSource:
    """کابل و هرات: sarafi.af (سرای شهزاده / بازار خراسان). د افغانستان بانک: dab.gov.af."""

    def __init__(self, get=None, delay=1.0):
        self.get, self.delay = get or (lambda u: _http_get(u)), delay

    def fetch(self):
        markets = {"kabul": [], "herat": [], "dab": []}
        for code in SARAFI_CODES:
            try:
                page = self.get(SARAFI.format(market="sarai-shahzada", code=code))
                for m, (buy, sell) in parse_sarafi(page, code).items():
                    markets[m].append({"code": code, "buy": round(buy, 4), "sell": round(sell, 4)})
            except Exception as e:  # یک ارز خراب نباید همه را خراب کند
                print(f"WARN {code}: {e}")
            time.sleep(self.delay)
        if not any(r["code"] == "USD" for r in markets["kabul"]):
            raise SourceNotConfigured("نرخ دالر کابل از sarafi.af خوانده نشد")
        try:
            markets["dab"] = parse_dab(self.get(DAB_URL))
        except Exception as e:
            print(f"WARN dab: {e}")
        if not any(r["code"] == "USD" for r in markets["dab"]):
            raise SourceNotConfigured("نرخ د افغانستان بانک خوانده نشد")
        return {"markets": {m: {"rates": r} for m, r in markets.items()}, "is_sample": False}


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
