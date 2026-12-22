import unittest
from collector.sources import RealSource, parse_dab, parse_sarafi

DAB = """<table><tr><th>ارزها</th><th>فروش نقده</th><th>خرید نقده</th><th>فروش انتقالی</th><th>خرید انتقالی</th></tr>
<tr><td>دالرامریکایی</td><td>67.5408</td><td>67.3408</td><td>67.4908</td><td>67.3908</td></tr>
<tr><td>روپیه پاکستانی</td><td>0.2399</td><td>0.2319</td><td>0.2369</td><td>0.2349</td></tr></table>
<h2>Average Rates</h2><table><tr><td>دالرامریکایی</td><td>67.0632</td><td>66.8632</td></tr></table>"""

PAGE = """<h1>USD/AFN</h1><div>خرید</div><div>67.40</div><div>فروش</div><div>67.45</div>
<table><tr><th>مارکیت</th><th>خرید</th><th>فروش</th></tr>
<tr><td><a href="x">مارکیت خراسان مارکیت</a></td><td>67.45</td><td>67.50</td></tr>
<tr><td><a href="y">د افغانستان بانک مارکیت</a></td><td>67.34</td><td>67.54</td></tr></table>"""


class T(unittest.TestCase):
    def test_dab_first_table_only(self):
        r = {x["code"]: x for x in parse_dab(DAB)}
        self.assertEqual((r["USD"]["buy"], r["USD"]["sell"]), (67.3408, 67.5408))
        self.assertEqual(r["PKR"]["sell"], 0.2399)

    def test_sarafi_markets(self):
        r = parse_sarafi(PAGE, "USD")
        self.assertEqual(r["kabul"], (67.40, 67.45))
        self.assertEqual(r["herat"], (67.45, 67.50))

    def test_per_thousand(self):
        r = parse_sarafi("خرید 235 فروش 236", "PKR")
        self.assertEqual(r["kabul"], (0.235, 0.236))

    def test_full_fetch_and_failure(self):
        s = RealSource(get=lambda u: DAB if "dab.gov.af" in u else PAGE, delay=0)
        d = s.fetch()
        self.assertFalse(d["is_sample"])
        self.assertEqual(d["markets"]["dab"]["rates"][0]["code"], "USD")
        self.assertTrue(d["markets"]["herat"]["rates"])
        bad = RealSource(get=lambda u: "<html></html>", delay=0)
        with self.assertRaises(Exception):
            bad.fetch()


if __name__ == "__main__":
    unittest.main()
