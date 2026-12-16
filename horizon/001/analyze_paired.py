#!/usr/bin/env python3
"""Offline analyser for preregistered Horizon 001 paired traffic windows."""

import argparse
from collections import Counter
import hashlib
import json
import re
import statistics
import sys
import unittest

MARKERS = 24
SCHEMA = "horizon-001-paired-v1"
FIELDS = ("on_time", "late", "missing", "emitted_after_cutoff", "duplicates")
TIMINGS = ("median_us", "max_us", "worker_cpu_ms")
ABORT_REASONS = {"thermal_limit", "sensor_unavailable", "worker_failure",
                 "operator_stop", "preflight_failure", "load_unverified", "other"}
STATES = ("complete", "incomplete", "unknown")


def integer(n):
    return type(n) is int


def metric(n):
    return type(n) in (int, float) and 0 <= n <= 1_000_000_000


def schedule_sha256(planned):
    """Commit to the ordered sequence of pair IDs and their assignments."""
    payload = json.dumps(list(planned.items()), ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256((SCHEMA + "\n" + payload).encode("ascii")).hexdigest()


def make_plan(seed):
    """Generate a balanced deterministic draw; no experiment is executed."""
    if not integer(seed) or not 0 <= seed < 2**64:
        raise ValueError("plan seed must be an unsigned 64-bit integer")
    ids = [f"P{i:02}" for i in range(1, 31)]
    ranked = sorted(ids, key=lambda pair: (
        hashlib.sha256(f"{SCHEMA}:order:{seed}:{pair}".encode("ascii")).digest(), pair))
    ab = set(ranked[:15])
    planned = {pair: ("AB" if pair in ab else "BA") for pair in ids}
    return {"schema": SCHEMA, "synthetic": False, "plan_seed": seed,
            "schedule_sha256": schedule_sha256(planned),
            "schedule": [{"pair": k, "order": v} for k, v in planned.items()],
            "blocks": []}


def checked_pairs(payload):
    if not isinstance(payload, dict) or payload.get("schema") != SCHEMA:
        raise ValueError("unsupported input schema")
    synthetic = payload.get("synthetic")
    if type(synthetic) is not bool:
        raise ValueError("synthetic must be true or false")
    schedule = payload.get("schedule")
    blocks = payload.get("blocks")
    if not isinstance(schedule, list) or not isinstance(blocks, list) or not schedule:
        raise ValueError("schedule and blocks must be arrays; schedule cannot be empty")
    if len(schedule) > 30 or len(blocks) > 300:
        raise ValueError("input exceeds the registered study size")
    planned = {}
    for s in schedule:
        if not isinstance(s, dict):
            raise ValueError("malformed schedule row")
        key, order = s.get("pair"), s.get("order")
        if not isinstance(key, str) or not re.fullmatch(r"P[0-9]{2}", key):
            raise ValueError("pair IDs must have the form P01")
        if key in planned or order not in ("AB", "BA"):
            raise ValueError("duplicate scheduled pair or invalid order")
        planned[key] = order
    if not synthetic and (len(planned) != 30 or Counter(planned.values()) != {"AB": 15, "BA": 15}):
        raise ValueError("physical schedule must declare 30 pairs, 15 AB and 15 BA")
    buckets = {key: {"A": [], "B": []} for key in planned}
    for b in blocks:
        if not isinstance(b, dict):
            raise ValueError("malformed block row")
        key, cond = b.get("pair"), b.get("condition")
        if not isinstance(key, str) or key not in planned or cond not in ("A", "B"):
            raise ValueError("block does not match a preregistered pair and condition")
        buckets[key][cond].append(b)
    return synthetic, planned, buckets


def assess_block(block, condition, expected_position):
    issues = []
    if type(block.get("position")) is not int or block["position"] != expected_position:
        issues.append("out_of_order")
    status = block.get("status")
    if status == "aborted":
        reason = block.get("reason")
        issues.append(reason if isinstance(reason, str) and reason in ABORT_REASONS else "reason_unrecorded")
        return "aborted", issues, None
    if status != "complete":
        return "invalid", issues + ["invalid_status"], None
    injected = block.get("load_induced")
    if injected is not (condition == "B"):
        issues.append("unverified_load_condition")
    if condition == "B":
        wall, cpu = (block.get(k) for k in ("load_wall_ns", "load_cpu_ns"))
        if not (integer(wall) and integer(cpu) and wall >= 2_000_000_000
                and 35 * wall <= 100 * cpu <= 65 * wall):
            issues.append("unverified_cpu_load")
    counts = [block.get(k) for k in FIELDS]
    if not all(integer(n) and n >= 0 for n in counts):
        issues.append("invalid_marker_counts")
    else:
        on, late, missing, emitted_late, _ = counts
        if on + late + missing != MARKERS or emitted_late > late + missing:
            issues.append("inconsistent_marker_counts")
    coverage = block.get("coverage_at_cutoff")
    if coverage not in STATES:
        issues.append("invalid_coverage")
    elif coverage == "complete" and counts[0] != MARKERS:
        # The traffic window's own closing mark must report all 24.
        issues.append("coverage_conflicts_with_reference")
    for field in TIMINGS:
        if block.get(field) is not None and not metric(block[field]):
            issues.append("invalid_" + field)
    if all(integer(n) and n >= 0 for n in counts) and counts[0] + counts[1] == 0:
        if any(block.get(k) is not None for k in ("median_us", "max_us")):
            issues.append("latency_without_received_markers")
    if metric(block.get("median_us")) and metric(block.get("max_us")) and block["median_us"] > block["max_us"]:
        issues.append("median_exceeds_max")
    if issues:
        return "invalid", issues, None
    metrics = {k: block.get(k) for k in FIELDS + TIMINGS}
    metrics["not_on_time"] = metrics["late"] + metrics["missing"]
    metrics["coverage_at_cutoff"] = coverage
    return "valid", [], metrics


def analyse(payload, *, expected_schedule=None):
    synthetic, planned, buckets = checked_pairs(payload)
    digest = schedule_sha256(planned)
    if not synthetic and expected_schedule is None:
        raise ValueError("physical analysis requires a separate preregistered schedule SHA-256")
    if expected_schedule is not None and (
        not isinstance(expected_schedule, str)
        or not re.fullmatch(r"[a-f0-9]{64}", expected_schedule)
        or expected_schedule != digest
    ):
        raise ValueError("schedule SHA-256 does not match the preregistered order")
    pairs = []
    states, invalid_reasons = Counter(), Counter()
    coverage = {cond: Counter() for cond in "AB"}
    deltas = {k: [] for k in ("not_on_time", *FIELDS, *TIMINGS)}
    eligible = 0
    for key, order in planned.items():
        row = {"pair": key, "planned_order": order, "blocks": {}}
        for cond in "AB":
            rows = buckets[key][cond]
            detail = []
            for b in rows:
                state, reasons, raw = assess_block(b, cond, order.index(cond) + 1)
                detail.append({"state": state, "reasons": reasons, "metrics": raw})
                invalid_reasons.update(reasons)
            if not rows:
                state = "not_attempted"
            elif len(rows) > 1:
                state = "duplicate"
                invalid_reasons["duplicate_condition_records"] += 1
            else:
                state = detail[0]["state"]
            states.update([state])
            row["blocks"][cond] = {"state": state, "records": detail}
        valid = all(row["blocks"][cond]["state"] == "valid" for cond in "AB")
        row["eligible"] = valid
        row["B_minus_A"] = None
        if valid:
            eligible += 1
            a, b = (row["blocks"][cond]["records"][0]["metrics"] for cond in "AB")
            coverage["A"].update([a["coverage_at_cutoff"]])
            coverage["B"].update([b["coverage_at_cutoff"]])
            row["B_minus_A"] = {}
            for k, values in deltas.items():
                d = None if a[k] is None or b[k] is None else b[k] - a[k]
                if d is not None:
                    values.append(d)
                row["B_minus_A"][k] = d
        pairs.append(row)
    return {
        "schema": SCHEMA + "-analysis",
        "synthetic": synthetic,
        "schedule_sha256": digest,
        "schedule_pin_verified": expected_schedule is not None,
        "scheduled_pairs": len(planned),
        "eligible_pairs": eligible,
        "ineligible_pairs": len(planned) - eligible,
        "recorded_blocks": len(payload["blocks"]),
        "block_slots_by_state": dict(states),
        "record_exclusion_reasons": dict(invalid_reasons),
        "eligible_coverage_counts": {cond: dict(coverage[cond]) for cond in "AB"},
        "B_minus_A_summary": {
            k: {"n_pairs": len(values), "median": statistics.median(values) if values else None,
                "min": min(values, default=None), "max": max(values, default=None)}
            for k, values in deltas.items()
        },
        "pairs": pairs,
    }


def strict_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def invalid_number(_):
    raise ValueError("non-finite JSON number")


def read_payload(stream):
    raw = stream.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("input exceeds 1 MB")
    return json.loads(raw, object_pairs_hook=strict_object, parse_constant=invalid_number)


def fixture_block(pair, cond, position, on=24, late=0, missing=0, **changes):
    b = {"pair": pair, "condition": cond, "position": position, "status": "complete",
         "load_induced": cond == "B", "on_time": on, "late": late, "missing": missing,
         "emitted_after_cutoff": 0, "duplicates": 0,
         "coverage_at_cutoff": "complete" if on == 24 else "incomplete"}
    if cond == "B":
        b.update(load_wall_ns=2_000_000_000, load_cpu_ns=1_000_000_000)
    b.update(changes)
    return b


def fixture(pairs, blocks):
    return {"schema": SCHEMA, "synthetic": True, "schedule": [
        {"pair": f"P{i:02}", "order": order} for i, order in enumerate(pairs, 1)], "blocks": blocks}


class Tests(unittest.TestCase):
    def test_signed_difference_and_unavailable_timing(self):
        a = fixture_block("P01", "A", 2, 23, 0, 1, median_us=12)
        b = fixture_block("P01", "B", 1, 21, 2, 1, median_us=15)
        result = analyse(fixture(["BA"], [b, a]))
        self.assertEqual(result["eligible_pairs"], 1)
        summary = result["B_minus_A_summary"]
        self.assertEqual(summary["not_on_time"]["median"], 2)
        self.assertEqual(summary["late"]["median"], 2)
        self.assertEqual(summary["missing"]["median"], 0)
        self.assertEqual(summary["median_us"]["median"], 3)
        self.assertEqual(summary["max_us"]["n_pairs"], 0)
        self.assertIsNone(summary["max_us"]["median"])

    def test_missing_aborted_duplicate_never_replaced(self):
        a, b = fixture_block("P01", "A", 1), fixture_block("P01", "B", 2)
        result = analyse(fixture(["AB", "BA", "AB"], [
            a, b, {**b, "status": "aborted", "reason": "thermal_limit"},
            fixture_block("P02", "B", 1, status="aborted", reason="sensor_unavailable"),
            fixture_block("P03", "A", 1)]))
        self.assertEqual(result["eligible_pairs"], 0)
        self.assertEqual(result["recorded_blocks"], 5)
        self.assertEqual(result["block_slots_by_state"], {
            "valid": 2, "duplicate": 1, "not_attempted": 2, "aborted": 1})
        self.assertEqual(result["record_exclusion_reasons"]["thermal_limit"], 1)

    def test_unverified_load_and_order_exclude_pair(self):
        result = analyse(fixture(["AB"], [
            fixture_block("P01", "A", 2), fixture_block("P01", "B", 1, load_cpu_ns=699_999_999)]))
        self.assertEqual(result["eligible_pairs"], 0)
        self.assertEqual(result["record_exclusion_reasons"], {
            "out_of_order": 2, "unverified_cpu_load": 1})

    def test_load_boundaries_inclusive_minimum_wall(self):
        for cpu in (700_000_000, 1_300_000_000):
            with self.subTest(cpu=cpu):
                self.assertEqual(assess_block(fixture_block("P01", "B", 2, load_cpu_ns=cpu), "B", 2)[0], "valid")
        for cpu, wall in ((1_300_000_001, 2_000_000_000), (1_000_000_000, 1_999_999_999)):
            self.assertEqual(assess_block(fixture_block("P01", "B", 2, load_cpu_ns=cpu, load_wall_ns=wall), "B", 2)[0], "invalid")

    def test_counts_coverage_and_emit_late_consistency(self):
        for k, v, reason in (
            ("late", True, "invalid_marker_counts"),
            ("missing", 2, "inconsistent_marker_counts"),
            ("emitted_after_cutoff", 1, "inconsistent_marker_counts"),
        ):
            b = fixture_block("P01", "A", 1, **{k: v})
            self.assertIn(reason, assess_block(b, "A", 1)[1])

    def test_preregistered_schedule_and_unknown_row(self):
        b = fixture_block("P02", "A", 1)
        with self.assertRaises(ValueError):
            analyse(fixture(["AB"], [b]))
        with self.assertRaises(ValueError):
            analyse({**fixture(["AB"], []), "synthetic": False})
        physical = {**fixture(["AB"] * 15 + ["BA"] * 15, []), "synthetic": False}
        pin = schedule_sha256({p["pair"]: p["order"] for p in physical["schedule"]})
        self.assertEqual(analyse(physical, expected_schedule=pin)["block_slots_by_state"],
                         {"not_attempted": 60})

    def test_plan_balance_and_reproducibility(self):
        plan = make_plan(2301)
        self.assertEqual(plan, make_plan(2301))
        self.assertNotEqual(plan["schedule_sha256"], make_plan(2303)["schedule_sha256"])
        self.assertEqual(Counter(row["order"] for row in plan["schedule"]), {"AB": 15, "BA": 15})
        self.assertTrue(analyse(plan, expected_schedule=plan["schedule_sha256"])["schedule_pin_verified"])
        self.assertEqual(plan["blocks"], [])
        for seed in (-1, 2**64, True):
            with self.assertRaises(ValueError):
                make_plan(seed)

    def test_physical_plan_needs_external_pin_even_if_input_has_hash(self):
        plan = make_plan(2301)
        with self.assertRaisesRegex(ValueError, "requires a separate"):
            analyse(plan)
        old_pin = plan["schedule_sha256"]
        plan["schedule"].reverse()
        plan["schedule_sha256"] = schedule_sha256({p["pair"]: p["order"] for p in plan["schedule"]})
        with self.assertRaisesRegex(ValueError, "does not match"):
            analyse(plan, expected_schedule=old_pin)

    def test_balanced_assignment_swap_is_rejected(self):
        plan = make_plan(2301)
        ab = next(row for row in plan["schedule"] if row["order"] == "AB")
        ba = next(row for row in plan["schedule"] if row["order"] == "BA")
        ab["order"], ba["order"] = ba["order"], ab["order"]
        with self.assertRaisesRegex(ValueError, "does not match"):
            analyse(plan, expected_schedule=plan["schedule_sha256"])

    def test_strict_json(self):
        import io
        for raw in ('{"x": 1, "x": 2}', '{"x": NaN}', '{"x": Infinity}'):
            with self.assertRaises(ValueError):
                read_payload(io.StringIO(raw))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", default="-", help="JSON path, or - for stdin")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--self-test", action="store_true")
    modes.add_argument("--plan-seed", type=int, help="emit an empty preregistered schedule")
    parser.add_argument("--expected-schedule-sha256", help="independently recorded schedule digest")
    args = parser.parse_args()
    if args.self_test:
        test = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
        return int(not test.wasSuccessful())
    try:
        if args.plan_seed is not None:
            if args.input != "-" or args.expected_schedule_sha256 is not None:
                parser.error("schedule generation cannot be combined with analysis inputs")
            print(json.dumps(make_plan(args.plan_seed), indent=2))
            return 0
        if args.input == "-":
            data = read_payload(sys.stdin)
        else:
            with open(args.input, encoding="utf-8") as stream:
                data = read_payload(stream)
        print(json.dumps(analyse(data, expected_schedule=args.expected_schedule_sha256), allow_nan=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Invalid study input: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
