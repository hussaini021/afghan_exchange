import json
import os
import tempfile
import unittest
from unittest import mock
from datetime import datetime, timezone

from collector.builder import ValidationError, build_payload, validate
from collector.main import main
from collector.sources import MockSource, RealSource, SourceNotConfigured

NOW = datetime(2026, 12, 21, 4, 0, tzinfo=timezone.utc)


def sample_payload():
    return build_payload(MockSource(NOW).fetch(), NOW)


class BuilderTests(unittest.TestCase):
    def test_mock_payload_is_valid_and_marked_sample(self):
        p = sample_payload()
        validate(p)
        self.assertTrue(p["is_sample"])
        self.assertEqual(set(p["markets"]), {"kabul", "herat", "dab"})
        self.assertEqual(p["generated_at"], "2026-12-21T04:00:00Z")

    def test_sell_below_buy_rejected(self):
        p = sample_payload()
        r = p["markets"]["kabul"]["rates"][0]
        r["sell"] = r["buy"] - 1
        with self.assertRaises(ValidationError):
            validate(p)

    def test_non_positive_rejected(self):
        p = sample_payload()
        p["markets"]["herat"]["rates"][0]["buy"] = 0
        with self.assertRaises(ValidationError):
            validate(p)

    def test_big_jump_rejected(self):
        prev = sample_payload()
        prev["is_sample"] = False  # نرخ قبلی واقعی است
        cur = sample_payload()
        for r in cur["markets"]["kabul"]["rates"]:
            r["buy"] *= 1.5
            r["sell"] *= 1.5
        with self.assertRaises(ValidationError):
            validate(cur, prev)

    def test_missing_market_rejected(self):
        p = sample_payload()
        del p["markets"]["dab"]
        with self.assertRaises(ValidationError):
            validate(p)


class SourceTests(unittest.TestCase):
    def test_mock_changes_between_half_hours(self):
        a = MockSource(NOW).fetch()
        b = MockSource(datetime(2026, 12, 21, 4, 30, tzinfo=timezone.utc)).fetch()
        self.assertNotEqual(a, b)

    def test_mock_same_within_slot(self):
        a = MockSource(NOW).fetch()
        b = MockSource(datetime(2026, 12, 21, 4, 10, tzinfo=timezone.utc)).fetch()
        self.assertEqual(a, b)

    def test_real_source_refuses_until_configured(self):
        with self.assertRaises(SourceNotConfigured):
            RealSource(get=lambda u: "<html></html>", delay=0).fetch()


class MainTests(unittest.TestCase):
    def test_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(main(["--out", d, "--source", "mock"]), 0)
            with open(os.path.join(d, "rates.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["schema_version"], 1)

    def test_real_source_fails_and_keeps_old_file(self):
        with tempfile.TemporaryDirectory() as d:
            main(["--out", d, "--source", "mock"])
            path = os.path.join(d, "rates.json")
            before = open(path, encoding="utf-8").read()
            with mock.patch("collector.sources._http_get", side_effect=OSError("offline")), \
                    mock.patch("collector.sources.time.sleep"):
                self.assertEqual(main(["--out", d, "--source", "real"]), 1)
            self.assertEqual(open(path, encoding="utf-8").read(), before)


    def test_real_data_accepted_after_sample(self):
        from collector.builder import build_payload, validate
        mock_old = build_payload({"markets": MockSource(NOW).fetch()["markets"], "is_sample": True})
        new = build_payload({"markets": {m: {"rates": [{"code": "TRY", "buy": 1.31, "sell": 1.32}]} for m in ("kabul", "herat", "dab")}})
        validate(new, mock_old)  # نباید خطا بدهد


if __name__ == "__main__":
    unittest.main()
