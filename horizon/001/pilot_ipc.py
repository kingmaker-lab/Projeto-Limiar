#!/usr/bin/env python3
"""Horizon 001: bounded Linux local-IPC timing, no sources beyond its own markers."""

import argparse
import json
import multiprocessing as mp
import os
import statistics
import time
import unittest

NS_PER_MS = 1_000_000
EVENTS = 24
STEP_NS = 12 * NS_PER_MS
START_DELAY_NS = 180 * NS_PER_MS
CLOSURE_DELAY_NS = 12 * NS_PER_MS
DEADLINE_GRACE_NS = 45 * NS_PER_MS
TIMEOUT_S = 2.0
REPETITIONS = 3


def assess(arrivals, cutoff):
    """Coverage at cutoff; ignores the independent emission reference."""
    unique = {seq for kind, seq, stamp in arrivals if kind == "event" and stamp <= cutoff}
    closes = [seq for kind, seq, stamp in arrivals if kind == "close" and stamp <= cutoff]
    if len(closes) != 1:
        return "unknown"
    return "complete" if unique == set(range(1, closes[0] + 1)) else "incomplete"


def reconcile(sent, arrivals, cutoff):
    """Match the first receive of each marker to the emission ledger."""
    sent_by_id = {(kind, seq): stamp for kind, seq, stamp in sent}
    if len(sent_by_id) != len(sent):
        raise ValueError("duplicate in reference")
    first = {}
    for kind, seq, stamp in arrivals:
        key = (kind, seq)
        if key not in sent_by_id or stamp < sent_by_id[key]:
            raise ValueError("unknown marker or inconsistent clock")
        first[key] = min(stamp, first.get(key, stamp))
    delays = []
    on_time = late = missing = emitted_late = duplicates = 0
    for key, start in sent_by_id.items():
        if key[0] != "event":
            continue
        emitted_late += start > cutoff
        if key not in first:
            missing += 1
        else:
            arrival = first[key]
            on_time += arrival <= cutoff
            late += arrival > cutoff
            delays.append(arrival - start)
    sample_count = sum(kind == "event" for kind, _, _ in arrivals)
    duplicates = sample_count - len(delays)
    close_delays = [first[key] - start for key, start in sent_by_id.items()
                    if key[0] == "close" and key in first]
    return {
        "on_time": on_time,
        "late": late,
        "missing": missing,
        "emitted_after_cutoff": emitted_late,
        "duplicates": duplicates,
        "median_us": round(statistics.median(delays) / 1000, 1) if delays else None,
        "max_us": round(max(delays) / 1000, 1) if delays else None,
        "closure_us": round(close_delays[0] / 1000, 1) if close_delays else None,
    }


def sleep_until(target):
    remaining_ns = target - time.monotonic_ns()
    while remaining_ns > 0:
        time.sleep(remaining_ns / 1_000_000_000)
        remaining_ns = target - time.monotonic_ns()


def emit(tx, rx, report, start, count, with_close):
    rx.close()
    reference = []
    lags = []
    cpu = time.process_time_ns()

    def publish(kind, seq, target):
        sleep_until(target)
        packet = f"{kind}:{seq}".encode("ascii")
        stamp = time.monotonic_ns()
        # Independent ledger: never delivered to the observer.
        reference.append((kind, seq, stamp))
        lags.append(stamp - target)
        tx.send_bytes(packet)

    for seq in range(1, count + 1):
        publish("event", seq, start + (seq - 1) * STEP_NS)
    last_target = start + max(0, count - 1) * STEP_NS
    if with_close:
        publish("close", count, last_target + CLOSURE_DELAY_NS)
    else:
        sleep_until(last_target + CLOSURE_DELAY_NS)
    # Transport stop is not a marker or evidence that a window was covered.
    tx.send_bytes(b"stop")
    report.send((reference, max(lags, default=None), time.process_time_ns() - cpu))
    report.close()
    tx.close()


def observe(tx, rx, report):
    tx.close()
    arrivals = []
    cpu = time.process_time_ns()
    while True:
        if not rx.poll(TIMEOUT_S):
            raise TimeoutError("observer did not receive local marker")
        packet = rx.recv_bytes(32)
        stamp = time.monotonic_ns()
        if packet == b"stop":
            break
        kind, value = packet.decode("ascii").split(":")
        arrivals.append((kind, int(value), stamp))
    report.send((arrivals, time.process_time_ns() - cpu))
    report.close()
    rx.close()


def run_trial(ctx, count, with_close):
    rx, tx = ctx.Pipe(duplex=False)
    sr, sw = ctx.Pipe(duplex=False)
    rr, rw = ctx.Pipe(duplex=False)
    now = time.monotonic_ns()
    start = now + START_DELAY_NS
    cutoff = start + max(0, count - 1) * STEP_NS + CLOSURE_DELAY_NS + DEADLINE_GRACE_NS
    receiver = ctx.Process(target=observe, args=(tx, rx, rw))
    sender = ctx.Process(target=emit, args=(tx, rx, sw, start, count, with_close))
    children = []
    try:
        for child in (receiver, sender):
            child.start()
            children.append(child)
        for fd in (tx, rx, sw, rw):
            fd.close()
        if not sr.poll(TIMEOUT_S) or not rr.poll(TIMEOUT_S):
            raise TimeoutError("local trial exceeded its time budget")
        reference, slip, sender_cpu = sr.recv()
        arrivals, receiver_cpu = rr.recv()
        for child in children:
            child.join(TIMEOUT_S)
            if child.exitcode != 0:
                raise RuntimeError("local pilot worker did not exit normally")
    finally:
        for fd in (tx, rx, sr, sw, rr, rw):
            fd.close()
        for child in children:
            if child.is_alive():
                child.terminate()
                child.join(0.25)
                if child.is_alive():
                    child.kill()
                    child.join()
            child.close()
    result = reconcile(reference, arrivals, cutoff)
    if count != result["on_time"] + result["late"] + result["missing"]:
        raise RuntimeError("reference count failed reconciliation")
    return {
        "coverage_at_cutoff": assess(arrivals, cutoff),
        "emitted": count,
        **result,
        "max_schedule_slip_us": round(slip / 1000, 1) if slip is not None else None,
        "worker_cpu_ms": round((sender_cpu + receiver_cpu) / NS_PER_MS, 3),
    }


def run_pilot():
    ctx = mp.get_context("fork")
    rows = []
    for repeat in range(1, REPETITIONS + 1):
        for name, count, closure in (
            ("traffic", EVENTS, True), ("explicit_quiet", 0, True),
            ("control_no_closure", 0, False),
        ):
            rows.append({"rep": repeat, "scenario": name, **run_trial(ctx, count, closure)})
    print(json.dumps({
        "protocol": "horizon-001-anonymous-pipe-v1",
        "repetitions": REPETITIONS,
        "events_per_traffic_window": EVENTS,
        "event_spacing_ms": STEP_NS // NS_PER_MS,
        "closure_offset_ms": CLOSURE_DELAY_NS // NS_PER_MS,
        "cutoff_after_scheduled_closure_ms": DEADLINE_GRACE_NS // NS_PER_MS,
        "clock": "monotonic_ns",
        "load_injection": False,
        "rows": rows,
    }, indent=2))


class Controls(unittest.TestCase):
    def test_quiet_vs_no_closure(self):
        self.assertEqual(assess([("close", 0, 100)], 100), "complete")
        self.assertEqual(assess([], 100), "unknown")

    def test_late_closure(self):
        self.assertEqual(assess([("close", 0, 101)], 100), "unknown")

    def test_duplicates_and_unexpected_sequence(self):
        a = [("event", 1, 70), ("event", 1, 71), ("close", 1, 80)]
        self.assertEqual(assess(a, 100), "complete")
        self.assertEqual(assess(a + [("event", 2, 99)], 100), "incomplete")
        self.assertEqual(reconcile([("event", 1, 69), ("close", 1, 79)], a, 100)["duplicates"], 1)
        self.assertEqual(assess(a + [("close", 1, 99)], 100), "unknown")

    def test_late_missing_and_inclusive_deadline(self):
        s = [("event", 1, 10), ("event", 2, 20), ("event", 3, 30), ("close", 3, 40)]
        a = [("event", 1, 100), ("event", 2, 101), ("close", 3, 102)]
        result = reconcile(s, a, 100)
        self.assertEqual([result[k] for k in ("on_time", "late", "missing")], [1, 1, 1])
        self.assertEqual(assess(a, 100), "unknown")
        self.assertEqual(assess(a, 102), "incomplete")

    def test_emission_after_cutoff(self):
        result = reconcile([("event", 1, 101)], [("event", 1, 102)], 100)
        self.assertEqual(result["emitted_after_cutoff"], 1)
        self.assertEqual(result["late"], 1)

    def test_clock_and_ledger_integrity(self):
        with self.assertRaises(ValueError):
            reconcile([("event", 1, 99)], [("event", 1, 98)], 100)
        with self.assertRaises(ValueError):
            reconcile([], [("event", 2, 98)], 100)
        with self.assertRaises(ValueError):
            reconcile([("event", 1, 99), ("event", 1, 100)], [], 100)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        result = unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        raise SystemExit(not result.wasSuccessful())
    if os.name != "posix" or "fork" not in mp.get_all_start_methods():
        parser.error("requires POSIX with fork and anonymous pipes")
    run_pilot()


if __name__ == "__main__":
    main()
