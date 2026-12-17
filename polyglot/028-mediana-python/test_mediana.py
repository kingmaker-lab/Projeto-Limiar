import io
import json
import subprocess
import sys
import unittest

from mediana import summarize


def fixture():
    return [dict(pair=p, position=i, arm=arm, workload="fixture",
                 checksum="a"*64, elapsed_ns=ns)
            for p, arms, times in (("p1", "AB", (10, 14)), ("p2", "BA", (18, 21)))
            for i, (arm, ns) in enumerate(zip(arms, times), 1)]


def encoded(rows):
    return b"".join(json.dumps(row).encode() + b"\n" for row in rows)


class MedianaTests(unittest.TestCase):
    def test_exact_half_nanosecond_and_paired(self):
        x = summarize(io.BytesIO(encoded(fixture())))
        self.assertEqual((x["pairs"], x["rows"], x["order_counts"]), (2, 4, {"AB": 1, "BA": 1}))
        self.assertEqual((x["p50_a_twice_ns"], x["p50_b_twice_ns"],
                          x["p50_paired_b_minus_a_twice_ns"], x["b_faster"]), (31, 32, 1, 1))

    def test_reject_incomplete_and_duplicate(self):
        rows = fixture()
        for sample in (rows[:-1], rows + [rows[0]], rows[:2], []):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                summarize(io.BytesIO(encoded(sample)))

    def test_reject_wrong_checksum_arm_workload_or_time(self):
        for key, value in (("checksum", "b"*64), ("arm", "A"), ("workload", "other"),
                           ("elapsed_ns", True), ("elapsed_ns", -1), ("elapsed_ns", float("inf"))):
            rows = fixture()
            rows[1][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                summarize(io.BytesIO(encoded(rows)))

    def test_reject_extra_duplicate_field_or_large_line(self):
        for data in (b'{"pair":"a","pair":"b"}\n', b' '*4097, encoded([dict(fixture()[0], x=0)])):
            with self.subTest(data=data[:32]), self.assertRaises(ValueError):
                summarize(io.BytesIO(data))

    def test_cli_success(self):
        r = subprocess.run([sys.executable, "mediana.py"],
                           input=encoded(fixture()), capture_output=True)
        self.assertEqual((r.returncode, r.stderr), (0, b""))
        self.assertEqual(json.loads(r.stdout)["pairs"], 2)

    def test_cli_disallows_partial_summary(self):
        data = encoded(fixture() + [dict(fixture()[0], pair="broken")])
        r = subprocess.run([sys.executable, "mediana.py"], input=data, capture_output=True)
        self.assertEqual((r.returncode, r.stdout), (2, b""))
        self.assertIn(b"no summary", r.stderr)
