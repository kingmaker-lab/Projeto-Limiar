"""PULSE 001: audit freshness of local, previously captured PULSE JSON."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
import math
import sys

PANELS = ("weather", "markets", "news")
STATES = ("fresh", "stale", "unknown", "unavailable")
MAX_BYTES = 1_048_576
MAX_ITEMS = 500
MAX_AGE = 31_536_000


def timestamp(value, *, rfc=False):
    if not isinstance(value, str) or not value or len(value) > 128:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        if not rfc:
            return None
        try:
            dt = parsedate_to_datetime(value)
        except (ValueError, OverflowError, TypeError):
            return None
    if dt is None or dt.tzinfo is None:
        return None
    try:
        return dt.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def is_number(value):
    return type(value) in (int, float) and -1e30 <= value <= 1e30 and math.isfinite(value)


def classify(value, now, max_age, *, rfc=False):
    if value is None or value == "":
        return {"state": "unknown", "reason": "no_observation_time"}
    observed = timestamp(value, rfc=rfc)
    if observed is None:
        return {"state": "unknown", "reason": "invalid_observation_time"}
    age = (now - observed).total_seconds()
    if age < 0:
        return {"state": "unknown", "reason": "observation_in_future"}
    return {"state": "fresh" if age <= max_age else "stale", "age_seconds": age}


def entries(panel, report, now, max_age):
    unavailable = {"state": "unavailable"}
    if report is None or (isinstance(report, dict) and "error" in report):
        return [unavailable | {"reason": "panel_unavailable"}]
    if not isinstance(report, dict):
        raise ValueError("panel must be a JSON object or null")
    if panel == "weather":
        current = report.get("current")
        if not isinstance(current, dict) or not is_number(current.get("temperature")):
            return [unavailable | {"reason": "no_temperature"}]
        # Original worker does not expose provider observation time. An explicit,
        # independently known time may be supplied as current.observedAt.
        return [classify(current.get("observedAt"), now, max_age)]

    items = report.get("items")
    if not isinstance(items, list) or len(items) > MAX_ITEMS:
        raise ValueError("panel items must be an array of at most 500 entries")
    if not items:
        return [unavailable | {"reason": "no_items"}]
    rows = []
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict):
            result = unavailable | {"reason": "invalid_item"}
        elif panel == "markets":
            price = item.get("price")
            result = (
                classify(item.get("asOf"), now, max_age)
                if is_number(price) and price > 0
                else unavailable | {"reason": "no_market_price"}
            )
        elif not isinstance(item.get("title"), str) or not item["title"].strip():
            result = unavailable | {"reason": "no_headline"}
        else:
            result = classify(item.get("published"), now, max_age, rfc=True)
        rows.append({"item": i} | result)
    return rows


def audit(snapshot, now, max_age, *, panel=None, panel_max_ages=None):
    if not isinstance(snapshot, dict):
        raise ValueError("snapshot must be a JSON object")
    if panel is None:
        selected = [p for p in PANELS if p in snapshot]
        if not selected:
            raise ValueError("bundle must contain at least one known PULSE panel")
        staged = ((p, snapshot[p]) for p in selected)
    else:
        staged = ((panel, snapshot),)
    staged = tuple(staged)
    overrides = panel_max_ages or {}
    selected_panels = {p for p, _ in staged}
    if any(p not in selected_panels or type(age) is not int or not 1 <= age <= MAX_AGE
           for p, age in overrides.items()):
        raise ValueError("panel threshold must target a present panel and be in range")
    effective_ages = {p: overrides.get(p, max_age) for p, _ in staged}
    panels = {p: entries(p, v, now, effective_ages[p]) for p, v in staged}
    counts = Counter(row["state"] for rows in panels.values() for row in rows)
    return {
        "schema": "pulse-001-v1",
        "evaluated_at": now.isoformat(),
        "max_age_seconds": max_age,
        **({"panel_max_age_seconds": effective_ages} if overrides else {}),
        "counts": {state: counts[state] for state in STATES},
        "panels": panels,
    }


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def invalid_constant(_):
    raise ValueError("non-finite JSON literal")


def load(stream):
    data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("input exceeds 1 MiB")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=invalid_constant)


def parse_panel_ages(raw, parser):
    overrides = {}
    for value in raw:
        panel, sep, age = value.partition("=")
        if (not sep or panel not in PANELS or panel in overrides
                or not 1 <= len(age) <= 8 or not age.isascii() or not age.isdecimal()
                or not 1 <= int(age) <= MAX_AGE):
            parser.error("--panel-max-age requires distinct weather|markets|news=SECONDS (1..31536000)")
        overrides[panel] = int(age)
    return overrides


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", help="local JSON file or - for stdin")
    parser.add_argument("--panel", choices=PANELS, help="input is one original endpoint body")
    parser.add_argument("--now", required=True, help="ISO 8601 reference time with timezone")
    parser.add_argument("--max-age-seconds", type=int, required=True,
                        help="explicit reference threshold, not an SLA")
    parser.add_argument("--panel-max-age", action="append", default=[], metavar="PANEL=SECONDS",
                        help="override the default threshold for one panel; repeatable")
    parser.add_argument("--fail-on", action="append", default=[],
                        choices=("stale", "unknown", "unavailable"),
                        help="return 3 if any selected state occurs; repeatable; still emits JSON")
    args = parser.parse_args(argv)
    overrides = parse_panel_ages(args.panel_max_age, parser)
    if args.panel and (set(overrides) - {args.panel}):
        parser.error("--panel-max-age must match --panel when one endpoint is selected")
    ref = timestamp(args.now)
    if ref is None or not 1 <= args.max_age_seconds <= MAX_AGE:
        parser.error("require timezone-aware --now and max age of 1 to 31536000 seconds")
    try:
        if args.snapshot == "-":
            snapshot = load(sys.stdin.buffer)
        else:
            with open(args.snapshot, "rb") as handle:
                snapshot = load(handle)
        result = audit(snapshot, ref, args.max_age_seconds, panel=args.panel,
                       panel_max_ages=overrides)
    except (OSError, UnicodeError, ValueError, RecursionError):
        # Parser errors can carry a path or private source text; do not echo them.
        print("PULSE: invalid or unreadable snapshot", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, allow_nan=False))
    return 3 if any(result["counts"][state] for state in args.fail_on) else 0


if __name__ == "__main__":
    raise SystemExit(main())
