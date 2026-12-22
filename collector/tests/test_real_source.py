import unittest
from collector.sources import (
    ALANCHAND_NAMES, ALANCHAND_KABUL_URL, DAB_URL, GOLD_247_URL,
    RealSource, SourceNotConfigured, parse_alanchand_kabul, parse_alanchand_update_timestamp,
    parse_dab, parse_gold247, parse_sarafi, _num,
)

DAB = """<table><tr><th>ارزها</th><th>فروش نقده</th><th>خرید نقده</th><th>فروش انتقالی</th><th>خرید انتقالی</th></tr>
<tr><td>دالرامریکایی</td><td>67.5408</td><td>67.3408</td><td>67.4908</td><td>67.3908</td></tr>
<tr><td>روپیه پاکستانی</td><td>0.2399</td><td>0.2319</td><td>0.2369</td><td>0.2349</td></tr></table>
<h2>Average Rates</h2><table><tr><td>دالرامریکایی</td><td>67.0632</td><td>66.8632</td></tr></table>"""

KABUL = """<p>آخرین به‌روزرسانی: ساعت ۱۴:۳۶ به وقت کابل</p><table>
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

GOLD = """<p>آخرین به‌روزرسانی: سه‌شنبه, ۲۲ دسامبر ۲۰۲۶, ۱۱:۱۸ بعدازظهر (کابل)</p><table>
<tr><th>واحد طلا</th><th>قیمت به افغانی</th><th>قیمت به دلار</th></tr>
<tr><td>اونس طلا</td><td>238850.71</td><td>3591.47</td></tr>
<tr><td>طلا عیار گرم 24</td><td>7,680.09</td><td>115.48</td></tr>
<tr><td>طلا عیار گرم 22</td><td>7,040.08</td><td>105.86</td></tr>
<tr><td>طلا عیار گرم 21</td><td>6,720.08</td><td>101.05</td></tr>
<tr><td>طلا عیار گرم 18</td><td>5,760.07</td><td>86.61</td></tr>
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

    def test_gold_values(self):
        from datetime import datetime, timezone
        gold = parse_gold247(GOLD, now=datetime(2026, 12, 22, 18, 50, tzinfo=timezone.utc))
        self.assertEqual(gold["24k_per_gram"], 7680.09)
        self.assertEqual(gold["18k_per_gram"], 5760.07)
        self.assertEqual(gold["updated_at"], "2026-12-22T23:18:00+04:30")

    def test_alanchand_source_update_time(self):
        from datetime import datetime, timezone
        stamp = parse_alanchand_update_timestamp(
            KABUL, now=datetime(2026, 12, 22, 18, 0, tzinfo=timezone.utc)
        )
        self.assertEqual(stamp, "2026-12-22T14:36:00+04:30")

    def test_persian_number_parsing(self):
        self.assertAlmostEqual(_num("۷٬۶۸۰٫۰۹"), 7680.09)

    def test_dab_first_table_only(self):
        rows = {r["code"]: r for r in parse_dab(DAB)}
        self.assertEqual((rows["USD"]["buy"], rows["USD"]["sell"]), (67.3408, 67.5408))
        self.assertEqual(rows["PKR"]["sell"], 0.2399)

    def test_sarafi_herat_and_per_thousand(self):
        rows = parse_sarafi(HERAT, "USD")
        self.assertEqual(rows["herat"], (67.45, 67.50))
        pkr = parse_sarafi("خرید 235 فروش 236", "PKR")
        self.assertEqual(pkr["kabul"], (0.235, 0.236))

    def test_real_fetch_uses_all_sources_without_live_network(self):
        calls = []
        def fake_get(url):
            calls.append(url)
            if url == ALANCHAND_KABUL_URL:
                return KABUL
            if url == GOLD_247_URL:
                return GOLD
            if url == DAB_URL:
                return DAB
            return HERAT
        payload = RealSource(get=fake_get, delay=0).fetch()
        self.assertFalse(payload["is_sample"])
        self.assertEqual(len(payload["markets"]["kabul"]["rates"]), len(ALANCHAND_NAMES))
        self.assertEqual(payload["gold"]["24k_per_gram"], 7680.09)
        self.assertTrue(payload["markets"]["herat"]["rates"])
        self.assertIn(GOLD_247_URL, calls)

    def test_incomplete_pages_are_rejected(self):
        with self.assertRaises(SourceNotConfigured):
            parse_alanchand_kabul("<html></html>")
        with self.assertRaises(SourceNotConfigured):
            parse_gold247("<html></html>")


if __name__ == "__main__":
    unittest.main()
