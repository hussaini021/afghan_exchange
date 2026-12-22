import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from collector.builder import ValidationError, build_payload, validate
from collector.main import main
from collector.sources import MockSource, SourceNotConfigured

NOW = datetime(2026, 12, 21, 4, 0, tzinfo=timezone.utc)


def sample_payload():
    return build_payload(MockSource(NOW).fetch(), NOW)


class BuilderTests(unittest.TestCase):
    def test_mock_payload_is_valid_and_marked_sample(self):
        payload = sample_payload()
        validate(payload)
        self.assertTrue(payload["is_sample"])
        self.assertEqual(set(payload["markets"]), {"kabul", "herat", "dab"})
        self.assertEqual(payload["generated_at"], "2026-12-21T04:00:00Z")
        self.assertEqual(payload["gold"]["24k_per_gram"], 7780.0)

    def test_sell_below_buy_rejected(self):
        payload = sample_payload()
        payload["markets"]["kabul"]["rates"][0]["sell"] = 1
        with self.assertRaises(ValidationError):
            validate(payload)

    def test_non_positive_rejected(self):
        payload = sample_payload()
        payload["markets"]["herat"]["rates"][0]["buy"] = 0
        with self.assertRaises(ValidationError):
            validate(payload)

    def test_big_jump_rejected(self):
        previous = sample_payload()
        current = sample_payload()
        for rate in current["markets"]["kabul"]["rates"]:
            rate["buy"] *= 1.5
            rate["sell"] *= 1.5
        with self.assertRaises(ValidationError):
            validate(current, previous)

    def test_source_update_timestamps_are_preserved(self):
        raw = MockSource(NOW).fetch()
        raw["markets"]["kabul"]["source_updated_at"] = "2026-12-21T08:30:00+04:30"
        raw["gold"]["updated_at"] = "2026-12-21T08:20:00+04:30"
        payload = build_payload(raw, NOW)
        self.assertEqual(payload["markets"]["kabul"]["source_updated_at"], "2026-12-21T08:30:00+04:30")
        self.assertEqual(payload["gold"]["updated_at"], "2026-12-21T08:20:00+04:30")

    def test_missing_market_rejected(self):
        payload = sample_payload()
        del payload["markets"]["dab"]
        with self.assertRaises(ValidationError):
            validate(payload)

    def test_missing_gold_rejected(self):
        payload = sample_payload()
        del payload["gold"]
        with self.assertRaises(ValidationError):
            validate(payload)

    def test_gold_jump_rejected(self):
        previous = sample_payload()
        current = sample_payload()
        current["gold"]["24k_per_gram"] *= 1.5
        with self.assertRaises(ValidationError):
            validate(current, previous)


class SourceTests(unittest.TestCase):
    def test_mock_changes_between_half_hours(self):
        first = MockSource(NOW).fetch()
        second = MockSource(datetime(2026, 12, 21, 4, 30, tzinfo=timezone.utc)).fetch()
        self.assertNotEqual(first, second)

    def test_mock_same_within_slot(self):
        first = MockSource(NOW).fetch()
        second = MockSource(datetime(2026, 12, 21, 4, 10, tzinfo=timezone.utc)).fetch()
        self.assertEqual(first, second)


class MainTests(unittest.TestCase):
    def test_writes_file(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(main(["--out", directory, "--source", "mock"]), 0)
            with open(os.path.join(directory, "rates.json"), encoding="utf-8") as file:
                payload = json.load(file)
            self.assertEqual(payload["schema_version"], 1)
            self.assertIn("gold", payload)

    def test_source_failure_keeps_previous_file(self):
        with tempfile.TemporaryDirectory() as directory:
            main(["--out", directory, "--source", "mock"])
            path = os.path.join(directory, "rates.json")
            with open(path, encoding="utf-8") as file:
                before = file.read()
            with patch("collector.main.get_source", side_effect=SourceNotConfigured("test source down")):
                self.assertEqual(main(["--out", directory, "--source", "real"]), 1)
            with open(path, encoding="utf-8") as file:
                self.assertEqual(file.read(), before)


if __name__ == "__main__":
    unittest.main()
