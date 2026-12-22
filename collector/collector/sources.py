"""منابع نرخ بازارهای افغانستان. فقط Python استاندارد؛ بدون API یا کلید پولی."""
import hashlib
import html as _html
import os
import re
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from html.parser import HTMLParser

from .builder import ValidationError

# صفحه عمومی نرخ کابل الان‌چند؛ جدول آن منبع نرخ سرای شهزاده را معرفی می‌کند.
ALANCHAND_KABUL_URL = "https://alanchand.com/currencies-price/kabul"
# صفحه عمومی XAU/AFN که قیمت طلا را در گرم و عیارهای گوناگون نشان می‌دهد.
GOLD_247_URL = "https://www.exchangerates247.com/fa/currency-converter/XAU/AFN/"
DAB_URL = "https://dab.gov.af/dr/exchange-rates"
SARAFI = "https://sarafi.af/fa/exchange-rates/{market}/{code}-AFN"
SARAFI_CODES = ["USD", "EUR", "GBP", "PKR", "AED", "SAR", "INR", "TRY"]
PER_THOUSAND = {"PKR", "INR"}

# برچسب‌های جدول عمومی کابل به کد داخلی. IRT واحد «تومان» است، نه ریال.
ALANCHAND_NAMES = {
    "دالر آمریکا": ("USD", 1),
    "یورو": ("EUR", 1),
    "کلدار پاکستان": ("PKR", 1000),
    "تومان ایران": ("IRT", 1_000_000),
    "درهم امارات": ("AED", 1),
    "ریال سعودی": ("SAR", 1),
    "پوند انگلیس": ("GBP", 1),
    "لیر ترکیه": ("TRY", 1),
    "روپیه هند": ("INR", 1000),
    "یوان چین": ("CNY", 1),
    "دالر کانادا": ("CAD", 1),
    "دالر آسترالیا": ("AUD", 1),
    "فرانک سویس": ("CHF", 1),
    "کرون سویدن": ("SEK", 1),
    "کرون ناروی": ("NOK", 1),
    "کرون دنمارک": ("DKK", 1),
    "روبل روسیه": ("RUB", 1),
    "دینار کویت": ("KWD", 1),
    "ریال قطر": ("QAR", 1),
    "دینار بحرین": ("BHD", 1),
    "ین جاپان": ("JPY", 1000),
}

_DAB_RAW = {
    "دالرامریکایی": "USD", "یورو": "EUR", "پوند استرلنگ": "GBP", "فرانک سویس": "CHF",
    "روپیه هندی": "INR", "روپیه پاکستانی": "PKR", "یووان چینایی": "CNY",
    "درهم امارات": "AED", "ریال سعودی": "SAR",
}
DAB_NAMES = {k.replace(" ", ""): v for k, v in _DAB_RAW.items()}
_DIGITS = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫٬،",
    "01234567890123456789.,,",
)


class SourceNotConfigured(Exception):
    """منبع پاسخ معتبر و قابل استفاده نداد."""


def _clean(s):
    return " ".join(_html.unescape(s).replace("\u200c", " ").replace("\xa0", " ").split())


def _normal_label(s):
    value = re.sub(r"[\u064B-\u065F\u0670]", "", _clean(s))
    return re.sub(r"\s+", "", value).replace("ي", "ی").replace("ك", "ک")


def _num(s):
    value = s.translate(_DIGITS).replace(",", "").replace("٬", "")
    match = re.search(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)", value)
    if not match:
        raise ValueError(f"عدد پیدا نشد: {s!r}")
    return float(match.group(0))


def _kabul_timestamp(hour, minute, now=None, meridiem=None):
    """ساعت محلی منبع را به ISO-8601 با منطقه زمانی کابل تبدیل می‌کند."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    local_now = current.astimezone(ZoneInfo("Asia/Kabul"))
    hour, minute = int(hour), int(minute)
    marker = re.sub(r"\s+", "", meridiem or "").lower()
    if marker in ("بعدازظهر", "pm", "شب"):
        hour = hour % 12 + 12
    elif marker in ("قبل ازظهر", "قبلازظهر", "am", "صبح"):
        hour = hour % 12
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        return None
    stamp = local_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if stamp > local_now + timedelta(minutes=5):
        stamp -= timedelta(days=1)
    return stamp.isoformat(timespec="seconds")


def parse_alanchand_update_timestamp(page, now=None):
    text = _clean(re.sub(r"<[^>]+>", " ", page)).translate(_DIGITS)
    text = re.sub(r"\s+", " ", text)
    match = re.search(r"آخرین\s*به\s*روزرسانی\s*:\s*ساعت\s*(\d{1,2})\s*:\s*(\d{2})", text)
    if not match:
        return None
    return _kabul_timestamp(match.group(1), match.group(2), now)


def _parse_gold_update_timestamp(page, now=None):
    text = _clean(re.sub(r"<[^>]+>", " ", page)).translate(_DIGITS)
    text = re.sub(r"\s+", " ", text)
    match = re.search(
        r"آخرین\s*به\s*روزرسانی.*?(\d{1,2})\s*:\s*(\d{2})\s*"
        r"(قبل\s*از\s*ظهر|قبل\s*ازظهر|بعد\s*از\s*ظهر|بعد\s*ازظهر|صبح|شب|AM|PM)",
        text, re.IGNORECASE,
    )
    if not match:
        return None
    marker = re.sub(r"\s+", "", match.group(3))
    return _kabul_timestamp(match.group(1), match.group(2), now, marker)


class _Rows(HTMLParser):
    """جمع‌آوری سلول‌های جدول؛ متن داخل لینک‌ها و spanها را نیز نگه می‌دارد."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self._row = None
        self._cell = None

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


def parse_alanchand_kabul(page):
    """جدول «نرخ اسعار سرای شهزاده امروز»؛ خروجی به ازای یک واحد هر ارز."""
    parser = _Rows()
    parser.feed(page)
    out = {}
    for row in parser.rows:
        if len(row) < 3:
            continue
        label = _normal_label(row[0])
        chosen = None
        for name, mapping in ALANCHAND_NAMES.items():
            if _normal_label(name) in label:
                chosen = mapping
                break
        if not chosen:
            continue
        code, divisor = chosen
        if code in out:
            continue
        try:
            buy = _num(row[1]) / divisor
            sell = _num(row[2]) / divisor
        except ValueError:
            continue
        if buy > 0 and sell >= buy:
            out[code] = {
                "code": code,
                "buy": round(buy, 8),
                "sell": round(sell, 8),
            }
    if "USD" not in out or len(out) < 10:
        raise SourceNotConfigured("جدول نرخ کابل الان‌چند ناقص یا قابل‌خواندن نیست")
    return list(out.values())


def parse_gold247(page, now=None):
    """قیمت طلا در AFN/گرم؛ عیار ۲۴ و ۱۸ برای صفحه خانه اجباری است."""
    parser = _Rows()
    parser.feed(page)
    gold = {}
    for row in parser.rows:
        if len(row) < 2:
            continue
        label = _normal_label(row[0])
        # عنوان‌های جدول در صفحه: «طلا عیار گرم 24» و «طلا عیار گرم 18».
        match = re.search(r"(?:گرم|جرام)(?:طلا)?(?:عیار)?(24|18)(?:عیار)?", label)
        if not match:
            match = re.search(r"(24|18)(?:k|عیار)", label, re.IGNORECASE)
        if not match:
            continue
        karat = int(match.group(1))
        try:
            price = _num(row[1])
        except ValueError:
            continue
        if price > 0:
            gold[f"{karat}k_per_gram"] = round(price, 2)
    if "24k_per_gram" not in gold or "18k_per_gram" not in gold:
        raise SourceNotConfigured("قیمت گرم طلای ۲۴ یا ۱۸ عیار از ExchangeRates247 خوانده نشد")
    if gold["18k_per_gram"] >= gold["24k_per_gram"]:
        raise ValidationError("قیمت طلای ۱۸ عیار باید کمتر از ۲۴ عیار باشد")
    source_time = _parse_gold_update_timestamp(page, now)
    if source_time:
        gold["updated_at"] = source_time
    return gold


def parse_dab(page):
    """جدول دری د افغانستان بانک: نام | فروش نقده | خرید نقده | ..."""
    p = _Rows()
    p.feed(page)
    out = {}
    for row in p.rows:
        code = DAB_NAMES.get(_normal_label(row[0])) if len(row) >= 3 else None
        if not code or code in out:
            continue
        try:
            sell, buy = _num(row[1]), _num(row[2])
        except ValueError:
            continue
        if buy > 0 and sell >= buy:
            out[code] = {"code": code, "buy": buy, "sell": sell}
    return list(out.values())


def parse_sarafi(page, code):
    """صفحه یک ارز در sarafi.af -> نرخ کابل و هرات؛ مخصوص بازار هرات."""
    text = _clean(re.sub(r"<[^>]+>", " ", page)).translate(_DIGITS)
    divisor = 1000 if code in PER_THOUSAND else 1
    result = {}
    match = re.search(r"خرید\s+([\d.,]+)\s+فروش\s+([\d.,]+)", text)
    if match:
        result["kabul"] = (_num(match[1]) / divisor, _num(match[2]) / divisor)
    match = re.search(r"مارکیت خراسان مارکیت\s+([\d.,]+)\s+([\d.,]+)", text)
    if match:
        result["herat"] = (_num(match[1]) / divisor, _num(match[2]) / divisor)
    return result


def _http_get(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AfghanExchangeBot/1.1 (+https://github.com; public exchange-rate collector)",
            "Accept": "text/html,application/xhtml+xml",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        return response.read().decode("utf-8", "replace")


class RealSource:
    """کابل: جدول الان‌چند؛ هرات: بازار خراسان sarafi.af؛ DAB: بانک مرکزی؛ طلا: ExchangeRates247."""

    def __init__(self, get=_http_get, delay=0.35):
        self.get = get
        self.delay = delay

    def fetch(self):
        try:
            kabul_page = self.get(ALANCHAND_KABUL_URL)
            kabul = parse_alanchand_kabul(kabul_page)
            kabul_updated_at = parse_alanchand_update_timestamp(kabul_page)
            gold = parse_gold247(self.get(GOLD_247_URL))
            dab = parse_dab(self.get(DAB_URL))
        except Exception as exc:
            if isinstance(exc, (SourceNotConfigured, ValidationError)):
                raise
            raise SourceNotConfigured(f"دریافت صفحهٔ نرخ/طلا موفق نشد: {exc}") from exc

        herat = []
        for code in SARAFI_CODES:
            try:
                page = self.get(SARAFI.format(market="sarai-shahzada", code=code))
                market_rates = parse_sarafi(page, code)
                if "herat" in market_rates:
                    buy, sell = market_rates["herat"]
                    if buy > 0 and sell >= buy:
                        herat.append({"code": code, "buy": round(buy, 8), "sell": round(sell, 8)})
            except Exception as exc:
                print(f"WARN Herat {code}: {exc}")
            if self.delay:
                time.sleep(self.delay)

        if not any(rate["code"] == "USD" for rate in herat):
            raise SourceNotConfigured("نرخ دالر هرات از sarafi.af خوانده نشد")
        if not any(rate["code"] == "USD" for rate in dab):
            raise SourceNotConfigured("نرخ دالر د افغانستان بانک خوانده نشد")

        return {
            "markets": {
                "kabul": {"rates": kabul, **({"source_updated_at": kabul_updated_at} if kabul_updated_at else {})},
                "herat": {"rates": herat},
                "dab": {"rates": dab},
            },
            "gold": gold,
            "is_sample": False,
        }


# نرخ‌های زیر فقط برای تست اپ/Collector هستند و هرگز به عنوان داده واقعی معرفی نشوند.
SAMPLE_BASE = {
    "USD": (68.0, 68.6), "EUR": (74.0, 75.0), "GBP": (86.0, 87.2),
    "PKR": (0.24, 0.25), "AED": (18.5, 18.8), "SAR": (18.1, 18.4),
    "INR": (0.80, 0.83), "TRY": (1.95, 2.05),
}
MARKET_FACTOR = {"kabul": 1.000, "herat": 0.998, "dab": 1.004}


class MockSource:
    """داده آزمایشی ثابت‌شونده در بازه نیم‌ساعته؛ فقط برای آزمون."""

    def __init__(self, now=None):
        self.now = now or datetime.now(timezone.utc)

    def _jitter(self, key):
        slot = self.now.strftime("%Y-%m-%d-%H") + ("a" if self.now.minute < 30 else "b")
        digest = hashlib.sha256(f"{slot}:{key}".encode()).digest()[0]
        return 1 + ((digest / 255.0) - 0.5) * 0.01

    def fetch(self):
        markets = {}
        for market, factor in MARKET_FACTOR.items():
            rates = []
            for code, (buy, sell) in SAMPLE_BASE.items():
                jitter = self._jitter(f"{market}:{code}")
                b, s = buy * factor * jitter, sell * factor * jitter
                digits = 4 if b < 1 else 2
                rates.append({"code": code, "buy": round(b, digits), "sell": round(s, digits)})
            markets[market] = {"rates": rates}
        return {
            "markets": markets,
            "gold": {"24k_per_gram": 7780.0, "18k_per_gram": 5835.0},
            "is_sample": True,
        }


def get_source(name):
    if name == "mock":
        return MockSource()
    if name == "real":
        return RealSource()
    raise ValueError(f"RATE_SOURCE نامعتبر: {name}")
