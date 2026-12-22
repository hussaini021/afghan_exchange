"""ساخت امن rates.json با حفظ داده معتبر قبلی در زمان قطعی منبع‌ها."""
import argparse
import json
import os
import sys
import tempfile

from .builder import ValidationError, build_payload, validate
from .sources import SourceNotConfigured, get_source


def _read_previous(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as file:
            previous = json.load(file)
        validate(previous)
        return previous
    except (OSError, ValueError, KeyError, TypeError, ValidationError):
        return None


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="public", help="پوشه خروجی")
    parser.add_argument("--source", default=os.environ.get("RATE_SOURCE", "mock"))
    args = parser.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    out_file = os.path.join(args.out, "rates.json")
    previous = _read_previous(out_file)
    try:
        source = get_source(args.source)
        raw = source.fetch(previous=previous)
        payload = build_payload(raw)
        validate(payload, previous)
    except (SourceNotConfigured, ValidationError, KeyError, ValueError, TypeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        print("آخرین فایل معتبر دست‌نخورده باقی ماند.", file=sys.stderr)
        return 1

    fd, temporary = tempfile.mkstemp(dir=args.out, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, out_file)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

    print(f"OK: {out_file} ({payload['generated_at']}, sample={payload['is_sample']})")
    for market, data in payload["markets"].items():
        print(f"MARKET {market}: {len(data.get('rates', []))} rates; status={data.get('source_status', 'unknown')}")
    for metal, data in payload.get("precious_metals", {}).items():
        print(f"METAL {metal}: {len(data.get('items', []))} items; status={data.get('source_status', 'unknown')}")
    for error in payload.get("source_errors", []):
        print(f"SOURCE_WARNING: {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
