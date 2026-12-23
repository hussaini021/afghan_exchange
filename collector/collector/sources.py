"""منابع عمومی بازار افغانستان؛ دریافت HTML عمومی، بدون API یا کلید پولی."""
import hashlib
import html as _html
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone, timedelta
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

from .builder import MAX_JUMP, ValidationError

ALANCHAND_KABUL_URL = "https://alanchand.com/currencies-price/kabul"
ALANCHAND_USD_URL = "https://alanchand.com/exchange-rates/usd-afn"
GOLD_247_URL = "https://www.exchangerates247.com/fa/currency-converter/XAU/AFN/"
SILVER_247_URL = "https://www.exchangerates247.com/fa/currency-converter/XAG/AFN/"
DAB_URL = "https://dab.gov.af/dr/exchange-rates"
SARAFI = "https://sarafi.af/fa/exchange-rates/{market}/{code}-AFN"
SARAFI_CODES = ["USD", "EUR", "GBP", "PKR", "AED", "SAR", "INR", "TRY"]
PER_THOUSAND = {"PKR", "INR", "JPY"}
MAX_SOURCE_AGE_HOURS = 72
MAX_KABUL_SOURCE_AGE_HOURS = 2

# جدول عمومی کابل (۲۱ ارز). ضرایب: کلدار/روپیه/ین برای هزار و تومان برای یک میلیون.
ALANCHAND_NAMES = {
    "دالر آمریکا": ("USD", 1), "یورو": ("EUR", 1),
    "کلدار پاکستان": ("PKR", 1000), "تومان ایران": ("IRT", 1_000_000),
    "درهم امارات": ("AED", 1), "ریال سعودی": ("SAR", 1),
    "پوند انگلیس": ("GBP", 1), "لیر ترکیه": ("TRY", 1),
    "روپیه هند": ("INR", 1000), "یوان چین": ("CNY", 1),
    "دالر کانادا": ("CAD", 1), "دالر آسترالیا": ("AUD", 1),
    "فرانک سویس": ("CHF", 1), "کرون سویدن": ("SEK", 1),
    "کرون ناروی": ("NOK", 1), "کرون دنمارک": ("DKK", 1),
    "روبل روسیه": ("RUB", 1), "دینار کویت": ("KWD", 1),
    "ریال قطر": ("QAR", 1), "دینار بحرین": ("BHD", 1),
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
_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    "جنوری": 1, "فبروری": 2, "مارچ": 3, "اپریل": 4, "می": 5, "جون": 6,
    "جولای": 7, "اگست": 8, "سپتامبر": 9, "اکتوبر": 10, "نوامبر": 11, "دسامبر": 12,
}
_AFGHAN_SOLAR_MONTHS = {
    "حمل": 1, "ثور": 2, "جوزا": 3, "سرطان": 4, "اسد": 5, "سنبله": 6,
    "میزان": 7, "عقرب": 8, "قوس": 9, "جدی": 10, "دلو": 11, "حوت": 12,
}


class SourceNotConfigured(Exception):
    """هیچ دادهٔ قابل استفاده‌ای از منبع‌ها یا کش قبلی موجود نیست."""


def _clean(s):
    return " ".join(_html.unescape(s).replace("\u200c", " ").replace("\xa0", " ").split())


def _normal_label(s):
    value = _clean(s).translate(_DIGITS)
    value = re.sub(r"[\u064B-\u065F\u0670]", "", value)
    return re.sub(r"\s+", "", value).replace("ي", "ی").replace("ك", "ک")


def _num(s):
    value = _clean(s).translate(_DIGITS).replace(",", "").replace("٬", "")
    match = re.search(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)", value)
    if not match:
        raise ValueError(f"عدد پیدا نشد: {s!r}")
    return float(match.group(0))


def _kabul_timestamp(hour, minute, now=None, meridiem=None, date_parts=None):
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    local_now = current.astimezone(ZoneInfo("Asia/Kabul"))
    hour, minute = int(hour), int(minute)
    marker = re.sub(r"\s+", "", meridiem or "").lower()
    if marker in ("بعدازظهر", "بعدازظهر", "pm", "شب"):
        hour = hour % 12 + 12
    elif marker in ("قبل ازظهر", "قبلازظهر", "am", "صبح"):
        hour = hour % 12
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        return None
    if date_parts:
        year, month, day = date_parts
        try:
            stamp = local_now.replace(year=year, month=month, day=day,
                                      hour=hour, minute=minute, second=0, microsecond=0)
        except ValueError:
            return None
    else:
        stamp = local_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if stamp > local_now + timedelta(minutes=5):
            stamp -= timedelta(days=1)
    return stamp.isoformat(timespec="seconds")


def _jalali_to_gregorian(year, month, day):
    """Convert an Afghan solar (Jalali) date to Gregorian using integer arithmetic."""
    jy = int(year) + 1595
    jm, jd = int(month), int(day)
    days = -355668 + (365 * jy) + ((jy // 33) * 8) + (((jy % 33) + 3) // 4) + jd
    days += (jm - 1) * 31 if jm <= 6 else ((jm - 7) * 30) + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        gy += 100 * ((days - 1) // 36524)
        days = (days - 1) % 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    leap = (gy % 4 == 0 and gy % 100 != 0) or gy % 400 == 0
    month_days = [0, 31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    while gm <= 12 and gd > month_days[gm]:
        gd -= month_days[gm]
        gm += 1
    return date(gy, gm, gd)


def _current_afghan_solar_date(now=None):
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    local_date = current.astimezone(ZoneInfo("Asia/Kabul")).date()
    for year in range(local_date.year - 622, local_date.year - 620):
        for month in range(1, 13):
            month_days = 31 if month <= 6 else (30 if month <= 11 else 29)
            for day in range(1, month_days + 1):
                try:
                    if _jalali_to_gregorian(year, month, day) == local_date:
                        return year, month, day
                except ValueError:
                    pass
    return None


def _strip_non_visible_html(page):
    """Remove executable/style payloads so JS strings are not parsed as page text."""
    page = re.sub(r"(?is)<!--.*?-->", " ", page)
    return re.sub(r"(?is)<(script|style|noscript)\b[^>]*>.*?</\1\s*>", " ", page)


def _solar_date_from_match(match, current_solar):
    day = int(match.group(1))
    month = _AFGHAN_SOLAR_MONTHS[match.group(2)]
    year_text = match.group(3) if match.lastindex and match.lastindex >= 3 else None
    current_year, current_month, current_day = current_solar
    year = int(year_text) if year_text else current_year
    if not year_text and (month, day) > (current_month, current_day):
        year -= 1
    return _jalali_to_gregorian(year, month, day)


class _VisibleBlocks(HTMLParser):
    """Extract visible text blocks while keeping paragraphs/table rows separate."""
    BLOCK_TAGS = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "li", "section", "article", "br"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.current = []

    def _flush(self):
        value = _clean(" ".join(self.current))
        if value:
            self.blocks.append(value)
        self.current = []

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCK_TAGS:
            self._flush()

    def handle_endtag(self, tag):
        if tag in self.BLOCK_TAGS:
            self._flush()

    def handle_data(self, data):
        if data and data.strip():
            self.current.append(data)

    def result(self):
        self._flush()
        return self.blocks


def _visible_text_blocks(page):
    parser = _VisibleBlocks()
    parser.feed(_strip_non_visible_html(page))
    return parser.result()


def _solar_date_from_match(match, current_solar):
    day = int(match.group(1))
    month = _AFGHAN_SOLAR_MONTHS[match.group(2)]
    year_text = match.group(3) if match.lastindex and match.lastindex >= 3 else None
    current_year, current_month, current_day = current_solar
    year = int(year_text) if year_text else current_year
    if not year_text and (month, day) > (current_month, current_day):
        year -= 1
    return _jalali_to_gregorian(year, month, day)


class _VisibleBlocks(HTMLParser):
    """Extract visible text blocks while keeping paragraphs/table rows separate."""
    BLOCK_TAGS = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "li", "section", "article", "br"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.current = []

    def _flush(self):
        value = _clean(" ".join(self.current))
        if value:
            self.blocks.append(value)
        self.current = []

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCK_TAGS:
            self._flush()

    def handle_endtag(self, tag):
        if tag in self.BLOCK_TAGS:
            self._flush()

    def handle_data(self, data):
        if data and data.strip():
            self.current.append(data)

    def result(self):
        self._flush()
        return self.blocks


def _visible_text_blocks(page):
    parser = _VisibleBlocks()
    parser.feed(_strip_non_visible_html(page))
    return parser.result()


def _solar_date_from_match(match, current_solar):
    day = int(match.group(1))
    month = _AFGHAN_SOLAR_MONTHS[match.group(2)]
    year_text = match.group(3) if match.lastindex and match.lastindex >= 3 else None
    current_year, current_month, current_day = current_solar
    year = int(year_text) if year_text else current_year
    if not year_text and (month, day) > (current_month, current_day):
        year -= 1
    return _jalali_to_gregorian(year, month, day)


def _parse_alanchand_timestamp(page, now=None):
    """Extract visible quote time and publication date; never read hidden JavaScript."""
    visible_html = _strip_non_visible_html(page)
    blocks = _visible_text_blocks(visible_html)
    text = _clean(" ".join(blocks)).translate(_DIGITS)
    current_solar = _current_afghan_solar_date(now)
    if not current_solar:
        return None

    update_block = next((block for block in blocks if re.search(
        r"آخرین\s*به\s*روزرسانی|last\s+updated|last\s+update", block, re.IGNORECASE
    )), None)
    if not update_block:
        return None
    update_text = _clean(update_block).translate(_DIGITS)
    update = re.search(r"آخرین\s*به\s*روزرسانی|last\s+updated|last\s+update", update_text, re.IGNORECASE)
    segment = update_text[update.start():]
    time_match = re.search(r"(?:ساعت\s*)?(\d{1,2})\s*:\s*(\d{2})", segment)
    if not time_match:
        return None
    hour, minute = time_match.group(1), time_match.group(2)
    after_time = segment[time_match.end():]

    # Prefer a date explicitly attached to the visible update line.
    solar = re.search(
        r"(?<![0-9])(\d{1,2})\s*(حمل|ثور|جوزا|سرطان|اسد|سنبله|میزان|عقرب|قوس|جدی|دلو|حوت)(?:\s*(\d{4}))?",
        after_time, re.IGNORECASE,
    )
    if solar:
        try:
            gd = _solar_date_from_match(solar, current_solar)
            return _kabul_timestamp(hour, minute, now, date_parts=(gd.year, gd.month, gd.day))
        except (KeyError, TypeError, ValueError):
            pass
    greg = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", after_time, re.IGNORECASE)
    if greg and _MONTHS.get(greg.group(2).lower()):
        return _kabul_timestamp(
            hour, minute, now,
            date_parts=(int(greg.group(3)), _MONTHS[greg.group(2).lower()], int(greg.group(1))),
        )

    # Older quotes carry their day below the time in the USD table row.
    rows = _Rows()
    rows.feed(visible_html)
    usd_row_time = None
    for row in rows.rows:
        if not row:
            continue
        label = _normal_label(row[0])
        is_usd = any(
            code == "USD" and _normal_label(name) in label
            for name, (code, _scale) in ALANCHAND_NAMES.items()
        )
        if not is_usd:
            continue
        row_text = _clean(" ".join(row)).translate(_DIGITS)
        row_time = re.search(r"(\d{1,2})\s*:\s*(\d{2})", row_text)
        if not row_time:
            continue
        usd_row_time = (row_time.group(1), row_time.group(2))
        after_row_time = row_text[row_time.end():]
        row_solar = re.search(
            r"(?<![0-9])(\d{1,2})\s*(حمل|ثور|جوزا|سرطان|اسد|سنبله|میزان|عقرب|قوس|جدی|دلو|حوت)(?:\s*(\d{4}))?",
            after_row_time, re.IGNORECASE,
        )
        if row_solar:
            try:
                gd = _solar_date_from_match(row_solar, current_solar)
                return _kabul_timestamp(row_time.group(1), row_time.group(2), now,
                                         date_parts=(gd.year, gd.month, gd.day))
            except (KeyError, TypeError, ValueError):
                return None
        break

    # Alanchand says a rate without a day label below its time was updated today.
    # Use the visible heading date only after confirming the USD row has no old-day label.
    headline = re.search(
        r"نرخ\s*اسعار\s*امروز.*?(\d{1,2})\s*(حمل|ثور|جوزا|سرطان|اسد|سنبله|میزان|عقرب|قوس|جدی|دلو|حوت)\s*(\d{4})",
        text, re.IGNORECASE,
    )
    if headline and usd_row_time:
        try:
            gd = _jalali_to_gregorian(
                int(headline.group(3)), _AFGHAN_SOLAR_MONTHS[headline.group(2)], int(headline.group(1))
            )
            return _kabul_timestamp(usd_row_time[0], usd_row_time[1], now,
                                    date_parts=(gd.year, gd.month, gd.day))
        except (KeyError, TypeError, ValueError):
            return None
    return None


def parse_alanchand_update_timestamp(page, now=None):
    # Alanchand's date is placed beside its update time; do not infer it from the headline.
    return _parse_alanchand_timestamp(page, now)


def _parse_page_timestamp(page, now=None):
    text = _clean(re.sub(r"<[^>]+>", " ", page)).translate(_DIGITS)
    text = re.sub(r"\s+", " ", text)
    full = re.search(
        r"(?:آخرین\s*به\s*روزرسانی\s*:?\s*)?[^,]{0,40},?\s*(\d{1,2})\s+([A-Za-zآ-ی]+)\s+(\d{4})\s*,?\s*"
        r"(\d{1,2})\s*:\s*(\d{2})\s*(قبل\s*از\s*ظهر|قبل\s*ازظهر|بعد\s*از\s*ظهر|بعد\s*ازظهر|صبح|شب|AM|PM)",
        text, re.IGNORECASE,
    )
    if full:
        month = _MONTHS.get(full.group(2).lower())
        if month:
            marker = re.sub(r"\s+", "", full.group(6))
            return _kabul_timestamp(full.group(4), full.group(5), now, marker,
                                    (int(full.group(3)), month, int(full.group(1))))
    time_match = re.search(
        r"آخرین\s*به\s*روزرسانی\s*:?\s*.*?ساعت\s*(\d{1,2})\s*:\s*(\d{2})"
        r"(?:\s*(قبل\s*از\s*ظهر|قبل\s*ازظهر|بعد\s*از\s*ظهر|بعد\s*ازظهر|صبح|شب|AM|PM))?",
        text, re.IGNORECASE,
    )
    if time_match:
        return _kabul_timestamp(time_match.group(1), time_match.group(2), now, time_match.group(3))
    # ExchangeRates247 commonly presents: "last update ..., 11:18 PM".
    time_match = re.search(
        r"آخرین\s*به\s*روزرسانی.*?(\d{1,2})\s*:\s*(\d{2})\s*"
        r"(قبل\s*از\s*ظهر|قبل\s*ازظهر|بعد\s*از\s*ظهر|بعد\s*ازظهر|صبح|شب|AM|PM)",
        text, re.IGNORECASE,
    )
    if time_match:
        marker = re.sub(r"\s+", "", time_match.group(3))
        return _kabul_timestamp(time_match.group(1), time_match.group(2), now, marker)
    return None


class _Rows(HTMLParser):
    """جمع‌آوری سلول‌های جدول، همراه متن لینک‌ها و spanها."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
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


def parse_alanchand_kabul(page):
    """جدول عمومی ۲۱ ارزی سرای شهزاده؛ خروجی قیمت به ازای یک واحد است."""
    parser = _Rows()
    parser.feed(_strip_non_visible_html(page))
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
            buy, sell = _num(row[1]) / divisor, _num(row[2]) / divisor
        except ValueError:
            continue
        if buy > 0 and sell >= buy:
            out[code] = {"code": code, "buy": round(buy, 8), "sell": round(sell, 8)}
    if "USD" not in out or len(out) < 10:
        raise SourceNotConfigured("جدول عمومی نرخ کابل الان‌چند ناقص یا قابل‌خواندن نیست")
    return list(out.values())


def parse_gold247(page, now=None):
    """همه عیارهای طلای منتشرشده و اونس را از جدول عمومی XAU/AFN می‌خواند."""
    parser = _Rows()
    parser.feed(page)
    items = []
    ounce = None
    for row in parser.rows:
        if len(row) < 2:
            continue
        label = _normal_label(row[0])
        try:
            price = _num(row[1])
        except ValueError:
            continue
        if price <= 0:
            continue
        if "اونس" in label:
            ounce = round(price, 2)
            continue
        match = re.search(r"(?:گرم|جرام)(?:طلا)?(?:عیار)?(24|22|21|18|14|12|10)", label)
        if not match:
            # ترتیب متفاوت عنوان‌ها در بعضی نسخه‌های HTML
            match = re.search(r"(24|22|21|18|14|12|10)(?:k|عیار)", label, re.IGNORECASE)
        if match:
            karat = int(match.group(1))
            items.append({
                "code": f"GOLD_{karat}K", "karat": karat,
                "purity": round(karat / 24, 5), "unit": "gram", "price_afn": round(price, 2),
            })
    by_code = {item["code"]: item for item in items}
    if not {"GOLD_24K", "GOLD_18K"}.issubset(by_code):
        raise SourceNotConfigured("قیمت گرم طلای ۲۴ یا ۱۸ عیار از صفحه عمومی ExchangeRates247 خوانده نشد")
    items = [by_code[key] for key in ["GOLD_24K", "GOLD_22K", "GOLD_21K", "GOLD_18K", "GOLD_14K", "GOLD_12K", "GOLD_10K"] if key in by_code]
    if len(items) < 4:
        raise SourceNotConfigured("جدول تمام عیارهای طلا ناقص است")
    if any(item["price_afn"] <= 0 for item in items):
        raise ValidationError("قیمت طلا باید مثبت باشد")
    return {
        "unit": "gram", "currency": "AFN", "ounce_price_afn": ounce,
        "items": items, "updated_at": _parse_page_timestamp(page, now), "source_url": GOLD_247_URL,
    }


def parse_silver247(page, now=None):
    """همه خلوص‌های نقره و اونس را از جدول عمومی XAG/AFN می‌خواند."""
    parser = _Rows()
    parser.feed(page)
    items, ounce = [], None
    allowed = [999, 958, 925, 875, 800, 585]
    for row in parser.rows:
        if len(row) < 2:
            continue
        label = _normal_label(row[0])
        try:
            price = _num(row[1])
        except ValueError:
            continue
        if price <= 0:
            continue
        if "اونس" in label:
            ounce = round(price, 2)
            continue
        match = re.search(r"(?:^|[^0-9])(999|958|925|875|800|585)(?:[^0-9]|$)", label)
        if match:
            purity = int(match.group(1))
            items.append({
                "code": f"SILVER_{purity}", "purity": purity,
                "unit": "gram", "price_afn": round(price, 2),
            })
    by_code = {item["code"]: item for item in items}
    if not {"SILVER_999", "SILVER_925"}.issubset(by_code):
        raise SourceNotConfigured("قیمت نقره ۹۹۹ یا ۹۲۵ از صفحه عمومی ExchangeRates247 خوانده نشد")
    items = [by_code[f"SILVER_{purity}"] for purity in allowed if f"SILVER_{purity}" in by_code]
    if len(items) < 3:
        raise SourceNotConfigured("جدول خلوص‌های نقره ناقص است")
    return {
        "unit": "gram", "currency": "AFN", "ounce_price_afn": ounce,
        "items": items, "updated_at": _parse_page_timestamp(page, now), "source_url": SILVER_247_URL,
    }


def parse_dab(page):
    """جدول دری د افغانستان بانک: نام | فروش نقده | خرید نقده."""
    parser = _Rows()
    parser.feed(_strip_non_visible_html(page))
    out = {}
    for row in parser.rows:
        code = DAB_NAMES.get(_normal_label(row[0])) if len(row) >= 3 else None
        if not code or code in out:
            continue
        try:
            sell, buy = _num(row[1]), _num(row[2])
        except ValueError:
            continue
        if buy > 0 and sell >= buy:
            out[code] = {"code": code, "buy": buy, "sell": sell}
    if "USD" not in out:
        raise SourceNotConfigured("جدول د افغانستان بانک ناقص است؛ ردیف دالر آمریکا پیدا نشد")
    return list(out.values())


def parse_sarafi(page, code):
    """صفحه هر ارز در sarafi.af را می‌خواند و فقط نرخ بازار خراسان را نگه می‌دارد."""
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
            "User-Agent": "Mozilla/5.0 (compatible; AfghanExchangeRates/2.0; public webpage reader)",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "fa,en;q=0.8",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(request, timeout=12) as response:
        if response.status != 200:
            raise SourceNotConfigured(f"HTTP {response.status} for {url}")
        body = response.read(3_000_000)
        if not body:
            raise SourceNotConfigured(f"صفحه خالی بود: {url}")
        return body.decode("utf-8", "replace")


def _old_market(previous, market):
    # Never carry sample/mock values into a real publication.
    if not previous or previous.get("is_sample"):
        return {}
    return previous.get("markets", {}).get(market, {})


def _merge_rates(fresh, old, label):
    """نرخ‌های مفقود/جهشی را از کش حفظ می‌کند تا یک سلول بد کل انتشار را متوقف نکند."""
    old_by_code = {row.get("code"): row for row in old.get("rates", []) if row.get("code")}
    merged = {row["code"]: dict(row) for row in fresh}
    held = []
    for code, old_row in old_by_code.items():
        new_row = merged.get(code)
        if new_row is None:
            merged[code] = dict(old_row)
            held.append(code)
            continue
        old_buy = float(old_row.get("buy", 0) or 0)
        if old_buy > 0 and abs(float(new_row["buy"]) - old_buy) / old_buy > MAX_JUMP:
            merged[code] = dict(old_row)
            held.append(code)
    return list(merged.values()), held


def _merge_metal(new_metal, old_metal, label):
    if not new_metal:
        return dict(old_metal) if old_metal else None, False
    old_items = {item.get("code"): item for item in (old_metal or {}).get("items", [])}
    merged = []
    held = False
    for item in new_metal.get("items", []):
        old = old_items.get(item.get("code"))
        if old and float(old.get("price_afn", 0) or 0) > 0:
            jump = abs(float(item["price_afn"]) - float(old["price_afn"])) / float(old["price_afn"])
            if jump > MAX_JUMP:
                merged.append(dict(old))
                held = True
                continue
        merged.append(dict(item))
    # مواردی که در صفحه جدید نیستند از cache حذف نمی‌شوند.
    present = {item.get("code") for item in merged}
    for code, item in old_items.items():
        if code not in present:
            merged.append(dict(item))
            held = True
    out = dict(new_metal)
    out["items"] = merged
    return out, held


class RealSource:
    """دریافت مستقل هر صفحه با ۳ تلاش؛ خرابی یک منبع، بازارهای دیگر را متوقف نمی‌کند."""
    def __init__(self, get=_http_get, delay=0.15, retries=3, backoff=(0.6, 1.4)):
        self.get = get
        self.delay = delay
        self.retries = max(1, retries)
        self.backoff = backoff
        self.errors = []
        self.now = datetime.now(timezone.utc)

    def _fetch_page(self, label, url):
        last_error = None
        for attempt in range(self.retries):
            try:
                return self.get(url)
            except Exception as exc:
                last_error = exc
                if attempt + 1 < self.retries:
                    delay = self.backoff[min(attempt, len(self.backoff) - 1)] if self.backoff else 1.0
                    print(f"WARN {label}: تلاش {attempt + 1}/{self.retries} شکست خورد: {exc}; retry in {delay}s")
                    time.sleep(delay)
        message = f"{label}: {type(last_error).__name__}: {last_error}"
        self.errors.append(message[:240])
        print(f"ERROR {message}")
        raise SourceNotConfigured(message) from last_error

    def _fresh_market(self, label, url, parser, previous, market):
        old = _old_market(previous, market)
        try:
            page = self._fetch_page(label, url)
            fresh = parser(page)
            merged, held = _merge_rates(fresh, old, label)
            result = {"rates": merged, "source_url": url,
                      "source_status": "partial" if held else "live"}
            if market == "kabul":
                source_time = parse_alanchand_update_timestamp(page, self.now)
                if not source_time:
                    raise SourceNotConfigured("تاریخ و ساعت نرخ کابل از متن قابل‌مشاهده صفحه پیدا نشد")
                parsed_time = datetime.fromisoformat(source_time).astimezone(timezone.utc)
                age_seconds = (self.now - parsed_time).total_seconds()
                if age_seconds < -300:
                    raise SourceNotConfigured("زمان اعلام‌شده نرخ کابل در آینده قرار دارد")
                result["source_updated_at"] = source_time
                if age_seconds > MAX_KABUL_SOURCE_AGE_HOURS * 3600:
                    result["source_status"] = "stale"
                    result["last_error"] = (
                        f"آخرین نرخ کابل بیش از {MAX_KABUL_SOURCE_AGE_HOURS} ساعت پیش منتشر شده است"
                    )
            if held:
                result["held_previous_codes"] = held
            return result
        except Exception as exc:
            self.errors.append(f"{label}: {exc}"[:240])
            if old.get("rates"):
                return {**old, "source_status": "stale", "last_error": str(exc)[:180]}
            return {"rates": [], "source_url": url, "source_status": "unavailable", "last_error": str(exc)[:180]}

    def _fresh_metal(self, label, url, parser, old_metal):
        try:
            page = self._fetch_page(label, url)
            fresh = parser(page, self.now)
            source_time = fresh.get("updated_at")
            if source_time:
                parsed = datetime.fromisoformat(source_time)
                age = (self.now - parsed.astimezone(timezone.utc)).total_seconds()
                if age > MAX_SOURCE_AGE_HOURS * 3600:
                    raise SourceNotConfigured(f"زمان اعلام‌شده منبع بیش از {MAX_SOURCE_AGE_HOURS} ساعت قدیمی است")
            merged, held = _merge_metal(fresh, old_metal, label)
            merged["source_status"] = "partial" if held else "live"
            if not merged.get("updated_at"):
                merged["updated_at"] = self.now.astimezone(ZoneInfo("Asia/Kabul")).isoformat(timespec="seconds")
            return merged
        except Exception as exc:
            self.errors.append(f"{label}: {exc}"[:240])
            if old_metal:
                return {**old_metal, "source_status": "stale", "last_error": str(exc)[:180]}
            return {"unit": "gram", "currency": "AFN", "items": [], "source_url": url,
                    "source_status": "unavailable", "last_error": str(exc)[:180]}

    def fetch(self, previous=None):
        self.errors = []
        self.now = datetime.now(timezone.utc)
        old_pm = {} if not previous or previous.get("is_sample") else previous.get("precious_metals", {})
        old_gold = old_pm.get("gold")
        old_silver = old_pm.get("silver")

        kabul = self._fresh_market("Alanchand Kabul", ALANCHAND_KABUL_URL,
                                   parse_alanchand_kabul, previous, "kabul")
        dab = self._fresh_market("Da Afghanistan Bank", DAB_URL,
                                 parse_dab, previous, "dab")

        # هرات مستقل است؛ شکست یک صفحه/ارز مانع نرخ‌های دیگر یا کابل نمی‌شود.
        old_herat = _old_market(previous, "herat")
        herat_fresh = []
        for code in SARAFI_CODES:
            url = SARAFI.format(market="sarai-shahzada", code=code)
            try:
                page = self._fetch_page(f"Sarafi Herat {code}", url)
                values = parse_sarafi(page, code)
                if "herat" in values:
                    buy, sell = values["herat"]
                    if buy > 0 and sell >= buy:
                        herat_fresh.append({"code": code, "buy": round(buy, 8), "sell": round(sell, 8)})
            except Exception:
                pass
            if self.delay:
                time.sleep(self.delay)
        herat_rates, herat_held = _merge_rates(herat_fresh, old_herat, "Herat")
        if herat_fresh:
            herat = {"rates": herat_rates, "source_url": "https://sarafi.af/",
                     "source_status": "partial" if herat_held else "live"}
            if herat_held:
                herat["held_previous_codes"] = herat_held
        elif old_herat.get("rates"):
            herat = {**old_herat, "source_status": "stale",
                     "last_error": "نرخ تازه هرات از sarafi.af دریافت نشد"}
        else:
            herat = {"rates": [], "source_url": "https://sarafi.af/", "source_status": "unavailable"}

        gold = self._fresh_metal("ExchangeRates247 Gold", GOLD_247_URL, parse_gold247, old_gold)
        silver = self._fresh_metal("ExchangeRates247 Silver", SILVER_247_URL, parse_silver247, old_silver)

        precious = {"gold": gold, "silver": silver}
        legacy_gold = None
        gold_by_code = {item.get("code"): item for item in gold.get("items", [])}
        if "GOLD_24K" in gold_by_code and "GOLD_18K" in gold_by_code:
            legacy_gold = {
                "unit": "gram", "currency": "AFN", "updated_at": gold.get("updated_at"),
                "source_status": gold.get("source_status", "unavailable"),
                "source_url": GOLD_247_URL,
                "24k_per_gram": gold_by_code["GOLD_24K"]["price_afn"],
                "18k_per_gram": gold_by_code["GOLD_18K"]["price_afn"],
            }
        elif previous and not previous.get("is_sample") and previous.get("gold"):
            legacy_gold = dict(previous["gold"])

        all_markets = {"kabul": kabul, "herat": herat, "dab": dab}
        has_data = any(item.get("rates") for item in all_markets.values()) or any(
            metal.get("items") for metal in precious.values())
        if not has_data:
            raise SourceNotConfigured("هیچ منبعی پاسخ نداد و کش قبلی نیز داده‌ای ندارد؛ فایل قبلی حفظ شد")
        return {
            "markets": all_markets,
            "gold": legacy_gold,
            "precious_metals": precious,
            "source_errors": self.errors,
            "is_sample": False,
        }


SAMPLE_BASE = {
    "USD": (68.0, 68.6), "EUR": (74.0, 75.0), "GBP": (86.0, 87.2),
    "PKR": (0.24, 0.25), "AED": (18.5, 18.8), "SAR": (18.1, 18.4),
    "INR": (0.80, 0.83), "TRY": (1.95, 2.05),
}
MARKET_FACTOR = {"kabul": 1.000, "herat": 0.998, "dab": 1.004}


class MockSource:
    """داده آزمایشی فقط برای تست؛ هیچ‌وقت به‌عنوان داده واقعی نمایش داده نشود."""
    def __init__(self, now=None):
        self.now = now or datetime.now(timezone.utc)

    def _jitter(self, key):
        slot = self.now.strftime("%Y-%m-%d-%H") + ("a" if self.now.minute < 30 else "b")
        digest = hashlib.sha256(f"{slot}:{key}".encode()).digest()[0]
        return 1 + ((digest / 255.0) - 0.5) * 0.01

    def fetch(self, previous=None):
        markets = {}
        for market, factor in MARKET_FACTOR.items():
            rates = []
            for code, (buy, sell) in SAMPLE_BASE.items():
                jitter = self._jitter(f"{market}:{code}")
                b, s = buy * factor * jitter, sell * factor * jitter
                digits = 4 if b < 1 else 2
                rates.append({"code": code, "buy": round(b, digits), "sell": round(s, digits)})
            markets[market] = {"rates": rates, "source_status": "sample"}
        mock_gold_items = [
            {"code": f"GOLD_{k}K", "karat": k, "purity": round(k/24, 5), "unit": "gram", "price_afn": round(7780*k/24, 2)}
            for k in (24, 22, 21, 18, 14, 12, 10)
        ]
        mock_silver_items = [
            {"code": f"SILVER_{p}", "purity": p, "unit": "gram", "price_afn": round(137*p/999, 2)}
            for p in (999, 958, 925, 875, 800, 585)
        ]
        gold24 = next(i["price_afn"] for i in mock_gold_items if i["code"] == "GOLD_24K")
        gold18 = next(i["price_afn"] for i in mock_gold_items if i["code"] == "GOLD_18K")
        slot = self.now.astimezone(ZoneInfo("Asia/Kabul")).replace(
            minute=0 if self.now.minute < 30 else 30, second=0, microsecond=0)
        stamp = slot.isoformat(timespec="seconds")
        return {
            "markets": markets,
            "gold": {"24k_per_gram": gold24, "18k_per_gram": gold18, "updated_at": stamp},
            "precious_metals": {
                "gold": {"unit": "gram", "currency": "AFN", "updated_at": stamp, "source_status": "sample", "items": mock_gold_items},
                "silver": {"unit": "gram", "currency": "AFN", "updated_at": stamp, "source_status": "sample", "items": mock_silver_items},
            },
            "is_sample": True,
        }


def get_source(name):
    if name == "mock":
        return MockSource()
    if name == "real":
        return RealSource()
    raise ValueError(f"RATE_SOURCE نامعتبر: {name}")
