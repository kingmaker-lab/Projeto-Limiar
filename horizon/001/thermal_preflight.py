#!/usr/bin/env python3
"""One read-only package temperature decision for Horizon 001. No workload."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import unittest

SYSFS = Path("/sys/class/thermal")
ZONE = re.compile(r"thermal_zone[0-9]+\Z")
MILLI_C = re.compile(r"[0-9]{1,6}\Z")
PACKAGE = "x86_pkg_temp"
LOW_MC = 1_000
HIGH_MC = 120_000
START_MC = 75_000
STOP_MC = 80_000


@dataclass(frozen=True)
class Decision:
    phase: str
    allowed: bool
    reason: str
    temperature_mC: int | None


def limits_valid(start, stop):
    return type(start) is int and type(stop) is int and LOW_MC <= start <= START_MC and start < stop <= STOP_MC


def decide(phase, root=SYSFS, *, start=START_MC, stop=STOP_MC):
    """Read sysfs fresh; an unreadable or ambiguous package sensor always denies."""
    if phase not in ("preflight", "monitor") or not limits_valid(start, stop):
        return Decision(phase, False, "invalid_configuration", None)

    def fail(reason):
        return Decision(phase, False, reason, None)

    try:
        zones = [z for z in root.iterdir() if ZONE.fullmatch(z.name)]
        matching = [
            z for z in zones
            if (z / "type").read_text(encoding="ascii").strip() == PACKAGE
        ]
    except (OSError, UnicodeError):
        # Unreadable zone types hide possible additional package sensors.
        return fail("sensor_discovery_unavailable")
    if not matching:
        return fail("sensor_missing")
    if len(matching) != 1:
        return fail("sensor_ambiguous")
    try:
        raw = (matching[0] / "temp").read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return fail("temperature_unavailable")
    if not MILLI_C.fullmatch(raw) or not LOW_MC <= (t := int(raw)) <= HIGH_MC:
        return fail("temperature_invalid")
    if phase == "preflight" and t > start:
        return Decision(phase, False, "too_warm_to_start", t)
    if phase == "monitor" and t >= stop:
        return Decision(phase, False, "thermal_limit", t)
    return Decision(phase, True, "within_limit_at_sample", t)


class SimulatedSysfs:
    """Read-only memory model of the sysfs subset needed by decide()."""

    def __init__(self, files, path=(), denied=()):
        self.files, self.path, self.denied = files, path, denied

    @property
    def name(self):
        return self.path[-1]

    def __truediv__(self, key):
        return SimulatedSysfs(self.files, self.path + (key,), self.denied)

    def iterdir(self):
        if self.path in self.denied:
            raise PermissionError
        keys = {k[0] for k in self.files}
        return [self / key for key in sorted(keys)]

    def read_text(self, encoding):
        if self.path in self.denied:
            raise PermissionError
        if self.path not in self.files:
            raise FileNotFoundError
        return self.files[self.path].decode(encoding)


def simulated(temp=b"48000", *, sysfs_key="thermal_zone12", **overrides):
    files = {(sysfs_key, "type"): b"x86_pkg_temp\n", (sysfs_key, "temp"): temp,
             ("thermal_zone1", "type"): b"other_sensor\n", ("cooling_device1", "type"): b"ignored\n"}
    return SimulatedSysfs(files, **overrides)


class Tests(unittest.TestCase):
    def test_boundaries_and_distinct_phases(self):
        for temp, preflight, monitor in ((74_999, True, True), (75_000, True, True),
                                         (75_001, False, True), (79_999, False, True),
                                         (80_000, False, False), (80_001, False, False)):
            with self.subTest(temp=temp):
                root = simulated(str(temp).encode() + b"\n")
                self.assertEqual(decide("preflight", root).allowed, preflight)
                self.assertEqual(decide("monitor", root).allowed, monitor)

    def test_discovery_by_type_not_index(self):
        root = simulated(sysfs_key="thermal_zone42")
        self.assertEqual(decide("preflight", root), Decision("preflight", True, "within_limit_at_sample", 48000))

    def test_missing_ambiguous_and_unreadable_discovery(self):
        root = simulated()
        root.files[("thermal_zone42", "type")] = b"x86_pkg_temp"
        self.assertEqual(decide("preflight", root).reason, "sensor_ambiguous")
        root.files[("thermal_zone12", "type")] = b"other_sensor"
        root.files[("thermal_zone42", "type")] = b"other_sensor"
        self.assertEqual(decide("monitor", root).reason, "sensor_missing")
        for lock in ([()], [("thermal_zone1", "type")]):
            s = simulated(denied=lock)
            self.assertEqual(decide("preflight", s).reason, "sensor_discovery_unavailable")

    def test_invalid_or_implausible_value(self):
        for raw in (b"", b"\xff", b"nan", b"Infinity", b"-5000", b"48000.0",
                    b"48000 48001", b"00000000048000", b"0", b"999", b"120001"):
            with self.subTest(raw=raw):
                d = decide("monitor", simulated(raw))
                self.assertFalse(d.allowed)
                self.assertIsNone(d.temperature_mC)

    def test_fresh_failure_overrides_good_previous_sample(self):
        s = simulated()
        self.assertTrue(decide("preflight", s).allowed)
        del s.files[("thermal_zone12", "temp")]
        self.assertEqual(decide("monitor", s), Decision("monitor", False, "temperature_unavailable", None))
        s.files[("thermal_zone12", "temp")] = b"81000"
        self.assertEqual(decide("monitor", s).reason, "thermal_limit")

    def test_custom_limits_must_be_lower(self):
        self.assertFalse(decide("monitor", simulated(), stop=80_001).allowed)
        self.assertFalse(decide("preflight", simulated(), start=75_001).allowed)
        self.assertFalse(decide("preflight", simulated(), start=75_000, stop=74_000).allowed)
        self.assertTrue(decide("preflight", simulated(), start=70_000, stop=76_000).allowed)
        self.assertFalse(decide("monitor", simulated(b"76000"), start=70_000, stop=76_000).allowed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("preflight", "monitor"), nargs="?")
    parser.add_argument("--start-limit-mc", type=int, default=START_MC)
    parser.add_argument("--stop-limit-mc", type=int, default=STOP_MC)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        run = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
        return int(not run.wasSuccessful())
    if args.phase is None:
        parser.error("choose preflight or monitor")
    d = decide(args.phase, start=args.start_limit_mc, stop=args.stop_limit_mc)
    print(json.dumps(asdict(d)))
    return 0 if d.allowed else 3


if __name__ == "__main__":
    raise SystemExit(main())
