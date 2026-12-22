import unittest
from collector.sources import parse_rates


HTML = """<table><tr><th>ارز</th><th>خرید</th><th>فروش</th></tr>
<tr><td>دالر آمریکا</td><td>۶۶.۸۵</td><td>۶۶.۹۰</td></tr>
<tr><td>هزار کلدار پاکستان</td><td>۲۳۵</td><td>۲۳۶</td></tr>
<tr><td>یک میلیون تومان ایران</td><td>۲۲۹</td><td>۲۳۰</td></tr></table>"""


class T(unittest.TestCase):
    def test_parse(self):
        r = {x["code"]: x for x in parse_rates(HTML)}
        self.assertEqual(r["USD"]["buy"], 66.85)
        self.assertEqual(r["PKR"]["sell"], 0.236)
        self.assertEqual(len(r), 2)


if __name__ == "__main__":
    unittest.main()
