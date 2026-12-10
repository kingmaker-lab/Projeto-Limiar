"""EXP-CER-II-002: policy contracts, recovery, reports and baseline semantics."""
import json
from pathlib import Path
import tempfile
import unittest

from cerberus import exp002


class Experiment002Tests(unittest.TestCase):
    def due(self, policy, step, last=0, ms=10, seconds=60):
        return exp002.policy_due(
            policy, step=step, last_step=last,
            unsaved_revisions=step-last, last_snapshot_ms=ms,
            step_seconds=seconds,
        )

    def test_baseline_does_not_create_a_snapshot(self):
        for step in (0, 1, 12, 120):
            self.assertFalse(self.due("baseline", step))

    def test_fixed_cadences_are_virtual_not_wall_clock(self):
        for interval, due in (
            ("fixed-5m", 5), ("fixed-15m", 15), ("fixed-60m", 60),
        ):
            with self.subTest(policy=interval):
                self.assertFalse(self.due(interval, due-1))
                self.assertTrue(self.due(interval, due))
                self.assertFalse(self.due(interval, due+1, last=due))

    def test_revision_count_cadences(self):
        self.assertFalse(self.due("revisions-5", 4))
        self.assertTrue(self.due("revisions-5", 5))
        self.assertFalse(self.due("revisions-10", 9))
        self.assertTrue(self.due("revisions-10", 10))

    def test_adaptive_cost_and_hard_caps(self):
        self.assertFalse(self.due("adaptive", 1, ms=1))
        self.assertTrue(self.due("adaptive", 2, ms=1))
        self.assertFalse(self.due("adaptive", 3, ms=200))
        self.assertTrue(self.due("adaptive", 8, ms=200))
        self.assertTrue(exp002.policy_due(
            "adaptive", step=15, last_step=0, unsaved_revisions=1,
            last_snapshot_ms=9999,
        ))

    def test_invalid_policy_and_timeline_fail_loudly(self):
        with self.assertRaises(ValueError):
            self.due("unknown", 2)
        with self.assertRaises(ValueError):
            self.due("adaptive", 1, last=2)
        with self.assertRaises(ValueError):
            exp002.run_campaign(sizes=(65,), steps=2, repetitions=1)
        with self.assertRaises(ValueError):
            exp002.run_campaign(policies=("baseline", "baseline"))
        with self.assertRaises(ValueError):
            exp002.run_trial(
                policy="baseline", size_mib=0, steps=1, repeat=0, seed=1,
            )

    def test_percentile_nearest_rank_and_empty_samples(self):
        self.assertIsNone(exp002.percentile([], 95))
        self.assertEqual(exp002.percentile([9, 1, 5, 3, 7], 95), 9)
        self.assertEqual(exp002.percentile([9, 1, 5, 3, 7], 50), 5)

    def test_baseline_declares_no_recovery_and_null_rpo(self):
        trial = exp002.run_trial(
            policy="baseline", size_mib=1, steps=3, repeat=0, seed=12,
        )
        self.assertEqual(trial["snapshots_created"], 0)
        self.assertEqual(trial["snapshot_bytes_generated"], 0)
        self.assertFalse(trial["recovery_succeeded"])
        self.assertIsNone(trial["rpo_revisions"])
        self.assertIsNone(trial["rto_proxy_ms"])
        self.assertFalse(trial["rpo_budget_met"])
        self.assertEqual(trial["fault_generation"], 3)

    def test_fixed_five_makes_real_backup_and_recovers_older_generation(self):
        trial = exp002.run_trial(
            policy="fixed-5m", size_mib=1, steps=6, repeat=0, seed=12,
        )
        self.assertEqual(trial["snapshots_created"], 2)
        self.assertEqual(trial["last_snapshot_generation"], 5)
        self.assertEqual(trial["fault_generation"], 6)
        self.assertEqual(trial["rpo_revisions"], 1)
        self.assertEqual(trial["rpo_virtual_seconds"], 60)
        self.assertTrue(trial["recovery_succeeded"])
        self.assertTrue(trial["rpo_budget_met"])
        self.assertGreater(trial["rto_proxy_ms"], 0)
        self.assertGreater(trial["snapshot_bytes_generated"], 0)
        self.assertGreater(trial["db_bytes_initial"], 0)
        self.assertGreater(trial["snapshot_work_wall_ms"], 0)

    def test_revision_policy_keeps_at_most_three_checkpoints(self):
        trial = exp002.run_trial(
            policy="revisions-5", size_mib=1, steps=16, repeat=0, seed=18,
        )
        self.assertEqual(trial["snapshots_created"], 4)
        self.assertEqual(trial["snapshots_retained"], 3)
        self.assertEqual(trial["last_snapshot_generation"], 15)
        self.assertEqual(trial["rpo_revisions"], 1)
        self.assertGreater(trial["snapshot_bytes_generated"],
                           trial["snapshot_bytes_retained"])

    def test_adaptive_maximum_unsaved_revisions_is_bounded(self):
        trial = exp002.run_trial(
            policy="adaptive", size_mib=1, steps=8, repeat=0,
            seed=25, assumed_rebuild_ms_per_revision=0,
        )
        self.assertEqual(trial["last_snapshot_generation"], 8)
        self.assertEqual(trial["rpo_revisions"], 0)
        self.assertTrue(trial["recovery_succeeded"])

    def test_report_includes_environment_and_rejects_overwrite(self):
        report = exp002.run_campaign(
            sizes=(1,), steps=2, repetitions=1,
            policies=("baseline", "revisions-5"), seed=2301,
        )
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["experiment"], "EXP-CER-II-002")
        self.assertEqual(len(report["observations"]), 2)
        self.assertEqual(report["design"]["rto_scope"],
                         "verify + recover + status + successful local TCP PING/PONG")
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "report"
            paths = exp002.write_report(report, target)
            self.assertEqual(len(paths), 2)
            self.assertTrue((target / "trials.csv").is_file())
            self.assertEqual(
                json.loads((target / "results.json").read_text())["schema_version"], 1,
            )
            with self.assertRaises(FileExistsError):
                exp002.write_report(report, target)


if __name__ == "__main__":
    unittest.main()
