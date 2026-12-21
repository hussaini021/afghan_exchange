"""اجرا:  python -m collector.main --out public"""
import argparse
import json
import os
import sys
import tempfile

from .builder import ValidationError, build_payload, validate
from .sources import SourceNotConfigured, get_source


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="public", help="پوشه خروجی")
    parser.add_argument("--source", default=os.environ.get("RATE_SOURCE", "mock"))
    args = parser.parse_args(argv)

    out_file = os.path.join(args.out, "rates.json")
    os.makedirs(args.out, exist_ok=True)

    previous = None
    if os.path.exists(out_file):
        try:
            with open(out_file, encoding="utf-8") as f:
                previous = json.load(f)
        except (OSError, ValueError):
            previous = None

    try:
        raw = get_source(args.source).fetch()
        payload = build_payload(raw)
        validate(payload, previous)
    except (SourceNotConfigured, ValidationError, KeyError, ValueError) as e:
        # خروج با خطا => workflow قرمز می‌شود، deploy نمی‌شود و نرخ قبلی سر جایش می‌ماند.
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    # نوشتن امن: اول فایل موقت، بعد جایگزینی
    fd, tmp = tempfile.mkstemp(dir=args.out, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    os.replace(tmp, out_file)
    print(f"OK: {out_file} ({payload['generated_at']}, sample={payload['is_sample']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
