import unittest
from datetime import datetime, timezone

from collector.sources import (
    ALANCHAND_NAMES, ALANCHAND_KABUL_URL, DAB_URL, GOLD_247_URL, SILVER_247_URL,
    RealSource, SourceNotConfigured, parse_alanchand_kabul,
    parse_alanchand_update_timestamp, parse_dab, parse_gold247, parse_silver247,
    parse_sarafi, _num,
)

DAB = """<table><tr><th>ارزها</th><th>فروش نقده</th><th>خرید نقده</th><th>فروش انتقالی</th><th>خرید انتقالی</th></tr>
<tr><td>دالرامریکایی</td><td>67.5408</td><td>67.3408</td><td>67.4908</td><td>67.3908</td></tr>
<tr><td>روپیه پاکستانی</td><td>0.2399</td><td>0.2319</td><td>0.2369</td><td>0.2349</td></tr></table>"""

KABUL = """<h1>نرخ اسعار امروز کابل — چهارشنبه ۲ جدی ۱۴۰۵</h1><p>آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل، سه‌شنبه ۱ جدی ۱۴۰۵</p><table>
<tr><th>ارز</th><th>خرید</th><th>فروش</th><th>تغییر</th><th>ساعت</th></tr>
<tr><td>دالر آمریکا</td><td>67.45</td><td>67.50</td><td>0.22%</td><td>14:36</td></tr>
<tr><td>یورو</td><td>72.20</td><td>72.40</td><td>0%</td><td>11:47</td></tr>
<tr><td>هزار کلدار پاکستان</td><td>236</td><td>236</td><td>0%</td><td>11:46</td></tr>
<tr><td>یک میلیون تومان ایران</td><td>232</td><td>232</td><td></td><td>—</td></tr>
<tr><td>درهم امارات</td><td>18.37</td><td>18.38</td><td></td><td>14:36</td></tr>
<tr><td>ریال سعودی</td><td>17.93</td><td>17.95</td><td></td><td>14:36</td></tr>
<tr><td>پوند انگلیس</td><td>86.00</td><td>86.30</td><td></td><td>11:38</td></tr>
<tr><td>لیر ترکیه</td><td>1.31</td><td>1.31</td><td></td><td>14:36</td></tr>
<tr><td>هزار روپیهٔ هند</td><td>727</td><td>728</td><td></td><td>14:36</td></tr>
<tr><td>یوان چین</td><td>10.06</td><td>10.07</td><td></td><td>14:36</td></tr>
<tr><td>دالر کانادا</td><td>46.97</td><td>47.01</td><td></td><td>14:36</td></tr>
<tr><td>دالر آسترالیا</td><td>43.85</td><td>43.88</td><td></td><td>14:36</td></tr>
<tr><td>فرانک سویس</td><td>78.00</td><td>78.06</td><td></td><td>14:36</td></tr>
<tr><td>کرون سویدن</td><td>6.43</td><td>6.44</td><td></td><td>14:36</td></tr>
<tr><td>کرون ناروی</td><td>6.80</td><td>6.81</td><td></td><td>14:36</td></tr>
<tr><td>کرون دنمارک</td><td>9.67</td><td>9.68</td><td></td><td>14:36</td></tr>
<tr><td>روبل روسیه</td><td>0.82</td><td>0.82</td><td></td><td>14:36</td></tr>
<tr><td>دینار کویت</td><td>216</td><td>216</td><td></td><td>14:36</td></tr>
<tr><td>ریال قطر</td><td>18.42</td><td>18.44</td><td></td><td>14:36</td></tr>
<tr><td>دینار بحرین</td><td>179</td><td>179</td><td></td><td>14:36</td></tr>
<tr><td>هزار ین جاپان</td><td>418</td><td>418</td><td></td><td>14:36</td></tr>
</table>"""

GOLD = """<p>آخرین به روزرسانی: سه‌شنبه, ۲۲ دسامبر ۲۰۲۶, ۱۱:۱۸ بعدازظهر (کابل)</p><table>
<tr><th>واحد طلا</th><th>قیمت به افغانی</th><th>قیمت به دلار</th></tr>
<tr><td>اونس طلا</td><td>238850.71</td><td>3591.47</td></tr>
<tr><td>طلا عیار گرم 24</td><td>7,680.09</td><td>115.48</td></tr>
<tr><td>طلا عیار گرم 22</td><td>7,040.08</td><td>105.86</td></tr>
<tr><td>طلا عیار گرم 21</td><td>6,720.08</td><td>101.05</td></tr>
<tr><td>طلا عیار گرم 18</td><td>5,760.07</td><td>86.61</td></tr>
<tr><td>طلا عیار گرم 14</td><td>4,480.05</td><td>67.36</td></tr>
<tr><td>طلا عیار گرم 12</td><td>3,840.04</td><td>57.74</td></tr>
<tr><td>طلا عیار گرم 10</td><td>3,200.04</td><td>48.12</td></tr>
</table>"""

SILVER = """<p>آخرین به روزرسانی: دوشنبه, ۲۱ دسامبر ۲۰۲۶, ۵:۰۳ بعدازظهر (کابل)</p><table>
<tr><th>واحد نقره</th><th>قیمت به افغانی</th><th>قیمت به دلار</th></tr>
<tr><td>اونس نقره</td><td>2836.11</td><td>42.65</td></tr>
<tr><td>نقره ای گرم ۹۹۹ (عیار 24, نقره ای خالص)</td><td>91.19</td><td>1.37</td></tr>
<tr><td>نقره گرم ۹۵۸ (Britannian silver)</td><td>87.36</td><td>1.31</td></tr>
<tr><td>نقره ای گرم ۹۲۵ (نقره استرلینگ)</td><td>84.35</td><td>1.27</td></tr>
<tr><td>نقره ای گرم ۸۷۵ (عیار 21)</td><td>79.79</td><td>1.20</td></tr>
<tr><td>نقره ای گرم ۸۰۰ (استاندارد)</td><td>72.95</td><td>1.10</td></tr>
<tr><td>سیلور گرام ۵۸۵ (14K)</td><td>53.35</td><td>0.80</td></tr>
</table>"""

HERAT = """<h1>USD/AFN</h1><div>خرید</div><div>67.40</div><div>فروش</div><div>67.45</div>
<table><tr><th>مارکیت</th><th>خرید</th><th>فروش</th></tr>
<tr><td><a href="x">مارکیت خراسان مارکیت</a></td><td>67.45</td><td>67.50</td></tr>
<tr><td><a href="y">د افغانستان بانک مارکیت</a></td><td>67.34</td><td>67.54</td></tr></table>"""


class RealSourceTests(unittest.TestCase):
    def test_alanchand_all_kabul_currencies_and_unit_scaling(self):
        rows = {r["code"]: r for r in parse_alanchand_kabul(KABUL)}
        self.assertEqual(len(rows), len(ALANCHAND_NAMES))
        self.assertEqual(rows["USD"]["buy"], 67.45)
        self.assertEqual(rows["PKR"]["buy"], 0.236)
        self.assertEqual(rows["INR"]["sell"], 0.728)
        self.assertEqual(rows["JPY"]["sell"], 0.418)
        self.assertEqual(rows["IRT"]["sell"], 0.000232)

    def test_gold_all_karats_and_timestamp(self):
        gold = parse_gold247(GOLD, now=datetime(2026, 12, 22, 18, 50, tzinfo=timezone.utc))
        self.assertEqual(len(gold["items"]), 7)
        self.assertEqual(gold["items"][0]["price_afn"], 7680.09)
        self.assertEqual(gold["ounce_price_afn"], 238850.71)
        self.assertEqual(gold["updated_at"], "2026-12-22T23:18:00+04:30")

    def test_silver_all_purities_and_timestamp(self):
        silver = parse_silver247(SILVER, now=datetime(2026, 12, 22, 18, 50, tzinfo=timezone.utc))
        self.assertEqual([x["purity"] for x in silver["items"]], [999, 958, 925, 875, 800, 585])
        self.assertEqual(silver["items"][2]["price_afn"], 84.35)
        self.assertEqual(silver["updated_at"], "2026-12-21T17:03:00+04:30")

    def test_alanchand_source_update_time_uses_date_next_to_update_not_today_heading(self):
        # Page heading says 2 Jadi, but the quote timestamp explicitly says 1 Jadi.
        stamp = parse_alanchand_update_timestamp(
            KABUL, now=datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc)
        )
        self.assertEqual(stamp, "2026-12-22T14:36:00+04:30")

    def test_alanchand_timestamp_falls_back_to_usd_row_date(self):
        page = KABUL.replace(
            "آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل، سه‌شنبه ۱ جدی ۱۴۰۵",
            "آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل",
        ).replace(
            "<td>14:36</td>", "<td>14:36 1 جدی</td>", 1
        )
        stamp = parse_alanchand_update_timestamp(
            page, now=datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc)
        )
        self.assertEqual(stamp, "2026-12-22T14:36:00+04:30")

    def test_alanchand_row_date_without_heading_year_uses_current_kabul_year(self):
        page = KABUL.replace(
            "۱۴۰۵</h1>", "</h1>"
        ).replace(
            "آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل، سه‌شنبه ۱ جدی ۱۴۰۵",
            "آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل",
        ).replace(
            "<td>14:36</td>", "<td>۱۴:۳۶۱ جدی</td>", 1
        )
        stamp = parse_alanchand_update_timestamp(
            page, now=datetime(2026, 12, 23, 11, 30, tzinfo=timezone.utc)
        )
        self.assertEqual(stamp, "2026-12-22T14:36:00+04:30")

    def test_alanchand_ignores_hidden_script_update_marker(self):
        page = KABUL.replace(
            "آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل، سه‌شنبه ۱ جدی ۱۴۰۵",
            "آخرین به‌روزرسانی: ساعت ۱۴:۰۴ به وقت کابل",
        ).replace("<td>14:36</td>", "<td>14:04</td>", 1)
        page = '<script>const hidden = "آخرین به‌روزرسانی: ساعت ۰۱:۰۰ به وقت کابل";</script>' + page
        stamp = parse_alanchand_update_timestamp(
            page, now=datetime(2026, 12, 23, 11, 24, tzinfo=timezone.utc)
        )
        self.assertEqual(stamp, "2026-12-23T14:04:00+04:30")

    def test_alanchand_timestamp_without_attached_date_is_not_assumed_to_be_today(self):
        page = "<p>آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل</p>"
        self.assertIsNone(parse_alanchand_update_timestamp(
            page, now=datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc)
        ))

    def test_alanchand_current_page_layout_uses_headline_date_when_usd_row_has_time_only(self):
        # The live layout puts 2 Jadi 1405 in the page title, but only the time
        # beside "آخرین update" and in the USD row.
        page = KABUL.replace(
            "آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل، سه‌شنبه ۱ جدی ۱۴۰۵",
            "آخرین به‌روزرسانی: ساعت ۱۴:۰۴ به وقت کابل",
        ).replace("<td>14:36</td>", "<td>14:04</td>", 1)
        stamp = parse_alanchand_update_timestamp(
            page, now=datetime(2026, 12, 23, 11, 24, tzinfo=timezone.utc)
        )
        self.assertEqual(stamp, "2026-12-23T14:04:00+04:30")

    def test_alanchand_current_quote_within_two_hours_is_live(self):
        page = KABUL.replace(
            "آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل، سه‌شنبه ۱ جدی ۱۴۰۵",
            "آخرین به‌روزرسانی: ساعت ۱۴:۰۴ به وقت کابل",
        ).replace("<td>14:36</td>", "<td>14:04</td>", 1)
        source = RealSource(get=lambda url: page, delay=0, retries=1)
        source.now = datetime(2026, 12, 23, 11, 24, tzinfo=timezone.utc)
        result = source._fresh_market(
            "Alanchand Kabul", ALANCHAND_KABUL_URL, parse_alanchand_kabul, None, "kabul"
        )
        self.assertEqual(result["source_updated_at"], "2026-12-23T14:04:00+04:30")
        self.assertEqual(result["source_status"], "live")

    def test_old_kabul_quote_is_marked_stale_using_actual_publication_date(self):
        source = RealSource(get=lambda url: KABUL, delay=0, retries=1)
        source.now = datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc)
        result = source._fresh_market("Alanchand Kabul", ALANCHAND_KABUL_URL,
                                      parse_alanchand_kabul, None, "kabul")
        self.assertEqual(result["source_updated_at"], "2026-12-22T14:36:00+04:30")
        self.assertEqual(result["source_status"], "stale")

    def test_persian_number_parsing(self):
        self.assertAlmostEqual(_num("۷٬۶۸۰٫۰۹"), 7680.09)

    def test_dab_first_table_only(self):
        rows = {r["code"]: r for r in parse_dab(DAB)}
        self.assertEqual((rows["USD"]["buy"], rows["USD"]["sell"]), (67.3408, 67.5408))
        self.assertEqual(rows["PKR"]["sell"], 0.2399)

    def test_dab_empty_or_unrelated_page_is_not_marked_live(self):
        with self.assertRaises(SourceNotConfigured):
            parse_dab("<html><table><tr><td>عنوان</td><td>100</td><td>101</td></tr></table></html>")

    def test_sarafi_herat_and_per_thousand(self):
        rows = parse_sarafi(HERAT, "USD")
        self.assertEqual(rows["herat"], (67.45, 67.50))
        pkr = parse_sarafi("خرید 235 فروش 236", "PKR")
        self.assertEqual(pkr["kabul"], (0.235, 0.236))

    def test_real_fetch_sources_are_independent(self):
        def fake_get(url):
            if url == ALANCHAND_KABUL_URL: return KABUL
            if url == GOLD_247_URL: return GOLD
            if url == SILVER_247_URL: return SILVER
            if url == DAB_URL: return DAB
            if "sarafi.af" in url: return HERAT
            raise AssertionError(url)
        raw = RealSource(get=fake_get, delay=0, retries=1).fetch()
        self.assertFalse(raw["is_sample"] if "is_sample" in raw else False)
        self.assertEqual(len(raw["markets"]["kabul"]["rates"]), len(ALANCHAND_NAMES))
        self.assertEqual(len(raw["precious_metals"]["gold"]["items"]), 7)
        self.assertEqual(len(raw["precious_metals"]["silver"]["items"]), 6)
        self.assertEqual(raw["markets"]["herat"]["source_status"], "live")

    def test_one_source_timeout_does_not_block_other_data_or_previous_cache(self):
        from collector.sources import MockSource
        old = MockSource(datetime(2026, 12, 21, 4, 0, tzinfo=timezone.utc)).fetch()
        old_payload = {"markets": old["markets"], "gold": old["gold"],
                       "precious_metals": old["precious_metals"], "is_sample": False}
        def fail(url):
            if url == GOLD_247_URL:
                raise TimeoutError("simulated source timeout")
            if url == SILVER_247_URL:
                return SILVER
            raise TimeoutError("simulated temporary failure")
        raw = RealSource(get=fail, delay=0, retries=1).fetch(previous=old_payload)
        self.assertTrue(raw["markets"]["kabul"]["rates"])
        self.assertEqual(raw["markets"]["kabul"]["source_status"], "stale")
        self.assertEqual(raw["precious_metals"]["gold"]["source_status"], "stale")
        self.assertTrue(raw["precious_metals"]["silver"]["items"])

    def test_timeout_retries_three_times(self):
        calls = []
        def fail(url):
            calls.append(url)
            raise TimeoutError("timeout")
        with self.assertRaises(SourceNotConfigured):
            RealSource(get=fail, delay=0, retries=3, backoff=(0,))._fetch_page("test", "https://example.test")
        self.assertEqual(len(calls), 3)

    def test_incomplete_pages_are_rejected(self):
        with self.assertRaises(SourceNotConfigured): parse_alanchand_kabul("<html></html>")
        with self.assertRaises(SourceNotConfigured): parse_gold247("<html></html>")
        with self.assertRaises(SourceNotConfigured): parse_silver247("<html></html>")


if __name__ == "__main__":
    unittest.main()
