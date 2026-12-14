"""Deterministic EXP-002 post-processing tests; no performance assertions."""
from pathlib import Path
import json
import tempfile
import unittest

from cerberus import exp002_analysis as analysis


def synthetic_row(repeat, policy, *, size=1):
    costs = {"fixed-5m": 10, "adaptive": 8, "baseline": 0}
    protected = policy != "baseline"
    return {
        "size_mib_requested": size,
        "repeat": repeat,
        "policy": policy,
        "seed": 2301,
        "steps": 12,
        "virtual_step_seconds": 60,
        "fault_generation": 12,
        "last_snapshot_generation": 12 if policy == "fixed-5m" else (11 if protected else None),
        "recovery_succeeded": protected,
        "rpo_virtual_seconds": 0 if policy == "fixed-5m" else (60 if protected else None),
        "rpo_budget_met": protected,
        "service_probe_errors": 0,
        "snapshot_work_cpu_ms": costs[policy] + repeat,
        "snapshot_work_wall_ms": costs[policy] + repeat + 1,
        "snapshot_bytes_generated": costs[policy] * 1000,
        "process_write_bytes_delta": 3000 + 10 * costs[policy],
        "service_probe_p95_ms": 1.5 if protected else None,
        "service_probe_p99_ms": None,
        "rpo_revisions": 0 if policy == "fixed-5m" else (
            1 if protected else None
        ),
        "rto_proxy_ms": 10 if policy == "fixed-5m" else (
            11 if protected else None
        ),
    }


def report(reps=3):
    return {
        "schema_version": 1,
        "experiment": "EXP-CER-II-002",
        "design": {
            "repetitions": reps, "sizes_mib": [1],
            "policies": ["adaptive", "fixed-5m", "baseline"],
            "steps": 12, "seed": 2301, "virtual_step_seconds": 60,
            "rpo_budget_revisions": 8, "rpo_budget_virtual_seconds": 900,
        },
        "environment": {"cpu_model": "SYNTHETIC TEST, NOT MEASURED"},
        "observations": [
            synthetic_row(i, policy)
            for i in range(reps) for policy in
            ("adaptive", "fixed-5m", "baseline")
        ],
    }


class Exp002AnalysisTests(unittest.TestCase):
    def test_paired_delta_is_by_same_repetition_not_row_order(self):
        result = analysis.analyze(report(3))
        self.assertEqual(len(result["summaries"]), 3)
        adaptive = next(x for x in result["paired_contrasts"]
                        if x["policy"] == "adaptive")
        self.assertEqual(adaptive["matched_repetitions"], 3)
        self.assertEqual(adaptive["snapshot_work_cpu_ms_delta_median"], -2)
        self.assertEqual(adaptive["rpo_revisions_delta_median"], 1)
        self.assertIsNone(adaptive["snapshot_work_cpu_ms_delta_ci95"])
        self.assertEqual(adaptive["service_probe_p99_ms_paired_samples"], 0)

    def test_unrecoverable_baseline_is_not_rto_zero(self):
        rows = analysis.analyze(report(3))["summaries"]
        baseline = next(x for x in rows if x["policy"] == "baseline")
        self.assertFalse(baseline["rpo_budget_passed_all"])
        self.assertIsNone(baseline["rto_proxy_ms_median"])
        self.assertEqual(baseline["rto_proxy_ms_samples"], 0)

    def test_uncertainty_only_after_at_least_ten_pairs(self):
        result = analysis.analyze(report(10))
        adaptive = next(x for x in result["paired_contrasts"]
                        if x["policy"] == "adaptive")
        self.assertEqual(adaptive["snapshot_work_cpu_ms_delta_ci95"], [-2, -2])

    def test_duplicate_trial_refused(self):
        source = report(1)
        source["observations"].append(source["observations"][0].copy())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            analysis.analyze(source)

    def test_missing_or_nonfinite_metric_refused(self):
        source = report(1)
        source["observations"][0]["snapshot_work_wall_ms"] = float("nan")
        with self.assertRaisesRegex(ValueError, "numeric"):
            analysis.analyze(source)
        source = report(1)
        source["observations"][0].pop("rpo_budget_met")
        with self.assertRaisesRegex(ValueError, "status"):
            analysis.analyze(source)

    def test_fake_zero_recovery_in_baseline_cannot_pass(self):
        source = report(1)
        row = next(r for r in source["observations"] if r["policy"] == "baseline")
        row.update(rpo_revisions=0, rpo_virtual_seconds=0, rto_proxy_ms=0,
                   rpo_budget_met=True)
        with self.assertRaisesRegex(ValueError, "no recovery requires null RPO/RTO"):
            analysis.analyze(source)
        row.update(recovery_succeeded=True, last_snapshot_generation=12)
        with self.assertRaisesRegex(ValueError, "baseline cannot report"):
            analysis.analyze(source)

    def test_incomplete_and_undeclared_trials_refused(self):
        source = report(2)
        source["observations"].pop()
        with self.assertRaisesRegex(ValueError, "1 missing trial"):
            analysis.analyze(source)
        source = report(1)
        source["observations"][0]["repeat"] = 1
        with self.assertRaisesRegex(ValueError, "not declared"):
            analysis.analyze(source)
        valid = analysis.analyze(report(2))
        self.assertEqual(valid["design_trials"], {"expected": 6, "observed": 6})

    def test_report_cannot_mix_trial_identity(self):
        for name, value in (("seed", 2303), ("virtual_step_seconds", 120), ("fault_generation", 11)):
            with self.subTest(name=name):
                source = report(1)
                source["observations"][0][name] = value
                with self.assertRaisesRegex(ValueError, name):
                    analysis.analyze(source)

    def test_rpo_rederived_from_recovered_generation(self):
        for field, value in (("rpo_revisions", 0), ("rpo_virtual_seconds", 1),
                             ("last_snapshot_generation", 13), ("rto_proxy_ms", None)):
            with self.subTest(field=field):
                source = report(1)
                source["observations"][0][field] = value
                with self.assertRaisesRegex(ValueError, "snapshot generation|inconsistent"):
                    analysis.analyze(source)

    def test_rpo_requires_both_limits(self):
        source = report(1)
        source["design"]["virtual_step_seconds"] = 120
        for row in source["observations"]:
            row["virtual_step_seconds"] = 120
        adaptive = source["observations"][0]
        adaptive.update(last_snapshot_generation=4, rpo_revisions=8, rpo_virtual_seconds=960,
                        rpo_budget_met=False)
        result = analysis.analyze(source)
        contrast = next(r for r in result["paired_contrasts"] if r["policy"] == "adaptive")
        self.assertFalse(contrast["all_rpo_budget_pass"])
        self.assertTrue(contrast["comparator_all_rpo_budget_pass"])
        adaptive["rpo_budget_met"] = True
        with self.assertRaisesRegex(ValueError, "RPO status conflicts"):
            analysis.analyze(source)

    def test_failed_recovery_is_a_negative_result_not_a_zero(self):
        source = report(1)
        row = source["observations"][0]
        row.update(recovery_succeeded=False, rpo_budget_met=False,
                   rpo_revisions=None, rpo_virtual_seconds=None, rto_proxy_ms=None)
        result = analysis.analyze(source)
        adaptive = next(r for r in result["summaries"] if r["policy"] == "adaptive")
        self.assertEqual(adaptive["recovery_successes"], 0)
        self.assertEqual(adaptive["rpo_budget_passes"], 0)
        self.assertIsNone(adaptive["rto_proxy_ms_median"])

    def test_export_creates_new_directory_and_preserves_schema(self):
        result = analysis.analyze(report(2))
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory) / "analysis"
            analysis.write_analysis(result, dest)
            self.assertEqual(
                json.loads((dest / "analysis.json").read_text())["schema_version"],
                1,
            )
            self.assertTrue((dest / "summary.csv").exists())
            self.assertTrue((dest / "contrasts.csv").exists())
            with self.assertRaises(FileExistsError):
                analysis.write_analysis(result, dest)


if __name__ == "__main__":
    unittest.main()
