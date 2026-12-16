"""Tests use synthetic local data only."""
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from audit import MAX_BYTES, MAX_ITEMS, audit, load, timestamp

BASE = Path(__file__).resolve().parent
NOW = timestamp("2026-12-16T12:00:00Z")
THRESHOLD = 600


class PulseTests(unittest.TestCase):
    def test_reproducible_fixture(self):
        fixture = json.loads((BASE / "fixtures/snapshot.json").read_text(encoding="utf-8"))
        report = audit(fixture, NOW, THRESHOLD)
        self.assertEqual(report["counts"], {
            "fresh": 2, "stale": 1, "unknown": 3, "unavailable": 1,
        })
        self.assertEqual(report["panels"]["weather"][0]["reason"], "no_observation_time")
        self.assertEqual(report["panels"]["markets"][1]["age_seconds"], 57_600)
        self.assertEqual(report["panels"]["markets"][3]["reason"], "observation_in_future")
        self.assertEqual(report["panels"]["news"][0]["age_seconds"], THRESHOLD)
        self.assertNotIn("Manchete", json.dumps(report))

    def test_issued_time_never_substitutes_observation(self):
        report = audit({
            "weather": {"updatedAt": NOW.isoformat(), "current": {"temperature": 0}},
            "markets": {"updatedAt": NOW.isoformat(), "items": [{"price": 10}]},
            "news": {"updatedAt": NOW.isoformat(), "items": [{"title": "fixture"}]},
        }, NOW, THRESHOLD)
        self.assertEqual(report["counts"]["fresh"], 0)
        self.assertEqual(report["counts"]["unknown"], 3)

    def test_weather_accepts_explicit_aware_observation(self):
        report = audit({"current": {"temperature": -12, "observedAt": "2026-12-16T08:59:00-03:00"}},
                       NOW, THRESHOLD, panel="weather")
        self.assertEqual(report["panels"]["weather"], [{"state": "fresh", "age_seconds": 60}])

    def test_timezone_and_bad_dates(self):
        for value in ("2026-12-16T12:00:00", "2026-02-30T12:00:00Z", {}, " "):
            with self.subTest(value=value):
                self.assertIsNone(timestamp(value, rfc=True))
        row = audit({"current": {"temperature": 0, "observedAt": "invalid"}},
                    NOW, THRESHOLD, panel="weather")["panels"]["weather"][0]
        self.assertEqual(row, {"state": "unknown", "reason": "invalid_observation_time"})

    def test_unavailable_is_distinct_from_missing_time(self):
        result = audit({
            "weather": {"error": "placeholder"},
            "markets": {"items": [{"price": True}, {"price": "12"}, {"price": -3}]},
            "news": {"items": []},
        }, NOW, THRESHOLD)
        self.assertEqual(result["counts"]["unavailable"], 5)
        self.assertEqual(result["counts"]["unknown"], 0)

    def test_empty_bundle_and_limits_fail(self):
        for value in ({}, {"weather": []}, {"news": {"items": [None] * (MAX_ITEMS + 1)}}):
            with self.subTest(value=type(value)), self.assertRaises(ValueError):
                audit(value, NOW, THRESHOLD)
        for data in (b'{"a":1,"a":2}', b'{"a":NaN}', b" " * (MAX_BYTES + 1)):
            with self.assertRaises(ValueError):
                load(io.BytesIO(data))

    def test_cli_stdout_matches_versioned_fixture(self):
        args = [sys.executable, "-B", str(BASE / "audit.py"), "-",
                "--now", "2026-12-16T12:00:00Z", "--max-age-seconds", str(THRESHOLD)]
        run = subprocess.run(args, input=(BASE / "fixtures/snapshot.json").read_bytes(),
                             capture_output=True, timeout=5)
        self.assertEqual(run.returncode, 0)
        self.assertEqual(run.stderr, b"")
        self.assertEqual(run.stdout, (BASE / "evidence/synthetic.json").read_bytes())
        rejected = subprocess.run(args, input=b'{"unexpected":"private fixture"}',
                                  capture_output=True, timeout=5)
        self.assertEqual(rejected.returncode, 1)
        self.assertEqual(rejected.stdout, b"")
        self.assertNotIn(b"private fixture", rejected.stderr)


    def test_cli_transport_and_panel_parity(self):
        fixture = BASE / "fixtures/snapshot.json"
        evidence = (BASE / "evidence/synthetic.json").read_bytes()
        snapshot = json.loads(fixture.read_bytes())
        expected = json.loads(evidence)
        # The two forms represent the same instant; this also checks offsets
        # on the CLI, not only in fields inside the snapshot.
        cmd = [sys.executable, "-B", str(BASE / "audit.py"),
               "--now", "2026-12-16T09:00:00-03:00",
               "--max-age-seconds", str(THRESHOLD)]

        def run(args, payload=None):
            result = subprocess.run(cmd + args, input=payload,
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, b"")
            return result.stdout

        self.assertEqual(run([str(fixture)]), evidence)
        self.assertEqual(run(["-"], fixture.read_bytes()), evidence)
        for panel, rows in expected["panels"].items():
            with self.subTest(panel=panel):
                raw = json.dumps(snapshot[panel], ensure_ascii=False).encode("utf-8")
                actual = json.loads(run(["--panel", panel, "-"], raw))
                self.assertEqual(actual["panels"], {panel: rows})
                self.assertEqual(actual["evaluated_at"], expected["evaluated_at"])
                for state, count in actual["counts"].items():
                    self.assertEqual(count, sum(row["state"] == state for row in rows))

if __name__ == "__main__":
    unittest.main()
