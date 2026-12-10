"""CERBERUS Fase II snapshots: offline failure and recovery experiments."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import unittest

from cerberus import core, snapshot


class SnapshotRecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "state.sqlite"
        self.key = os.urandom(32)
        self.key_path = self.root / "operator.key"
        self.key_path.write_bytes(self.key)
        self.key_path.chmod(0o600)
        self.anchor = self.root / "checkpoint"
        core.initialize(self.db, self.key)

    def apply(self, expected, maintenance=False, max_connections=140):
        change = core.seal(self.key, expected, {
            "maintenance": maintenance,
            "max_connections": max_connections,
        })
        return core.apply(self.db, self.key, change)

    def snapshot_at(self, generation):
        result = snapshot.create_snapshot(self.db, self.key, self.anchor)
        self.assertEqual(result["generation"], generation)
        return result

    def test_snapshot_package_is_consistent_and_authenticated(self):
        self.apply(0)
        self.snapshot_at(1)
        verified = snapshot.verify_snapshot(self.anchor, self.key)
        self.assertEqual(verified["generation"], 1)
        self.assertEqual(verified["snapshot_sha256"],
                         hashlib.sha256((self.anchor / "snapshot.sqlite").read_bytes()).hexdigest())
        self.assertEqual(verified["revision_mac"], verified["revision_mac"].lower())

    def test_recovery_after_database_loss_into_new_path(self):
        self.apply(0, maintenance=True)
        self.snapshot_at(1)
        # One valid revision after the recovery checkpoint is outside the RPO.
        self.apply(1, maintenance=False, max_connections=300)
        self.db.unlink()
        recovered = self.root / "recovered.sqlite"
        result = snapshot.recover_snapshot(self.anchor, self.key, recovered)
        self.assertEqual(result["generation"], 1)
        active = core.status(recovered, self.key)
        self.assertEqual(active["generation"], 1)
        self.assertEqual(active["policy"], {
            "maintenance": True, "max_connections": 140,
        })
        self.assertEqual(snapshot.verify_ancestry(recovered, self.key, self.anchor)["live_generation"], 1)

    def test_anchor_allows_legitimate_new_revisions(self):
        self.snapshot_at(0)
        self.apply(0)
        report = snapshot.verify_ancestry(self.db, self.key, self.anchor)
        self.assertEqual(report, {
            "snapshot_generation": 0, "live_generation": 1, "continuity": True,
        })

    def test_anchor_detects_database_rollback_to_older_valid_copy(self):
        old = self.root / "old.sqlite"
        shutil.copyfile(self.db, old)  # valid generation 0
        self.apply(0)
        self.snapshot_at(1)
        shutil.copyfile(old, self.db)
        self.assertEqual(core.status(self.db, self.key)["generation"], 0)
        with self.assertRaisesRegex(core.Rejected, "rollback"):
            snapshot.verify_ancestry(self.db, self.key, self.anchor)

    def test_snapshot_hash_detects_tampering_even_if_active_row_is_valid(self):
        self.apply(0)
        self.snapshot_at(1)
        with closing(sqlite3.connect(self.anchor / "snapshot.sqlite")) as conn, conn:
            conn.execute("UPDATE revisions SET policy=? WHERE generation=0",
                         ('{"maintenance":true,"max_connections":1}',))
        with self.assertRaisesRegex(core.Rejected, "digest"):
            snapshot.verify_snapshot(self.anchor, self.key)

    def test_manifest_mac_detects_rewritten_generation(self):
        self.snapshot_at(0)
        manifest_path = self.anchor / "manifest.json"
        data = json.loads(manifest_path.read_text())
        data["generation"] = 12
        manifest_path.write_text(json.dumps(data))
        with self.assertRaisesRegex(core.Rejected, "autenticação"):
            snapshot.verify_snapshot(self.anchor, self.key)

    def test_corrupted_history_prevents_backup(self):
        self.apply(0)
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute("UPDATE revisions SET mac=? WHERE generation=0",
                         ("0" * 64,))
        with self.assertRaisesRegex(core.Rejected, "integridade"):
            snapshot.create_snapshot(self.db, self.key, self.anchor)
        self.assertFalse(self.anchor.exists())

    def test_discontinuous_history_prevents_backup(self):
        self.apply(0)
        with sqlite3.connect(self.db) as conn:
            conn.execute("DELETE FROM revisions WHERE generation=0")
        with self.assertRaisesRegex(core.Rejected, "descontínuo"):
            snapshot.create_snapshot(self.db, self.key, self.anchor)
        self.assertFalse(self.anchor.exists())

    def test_restore_never_overwrites_active_database(self):
        self.snapshot_at(0)
        old = self.db.read_bytes()
        with self.assertRaisesRegex(core.Rejected, "inexistente"):
            snapshot.recover_snapshot(self.anchor, self.key, self.db)
        self.assertEqual(self.db.read_bytes(), old)

    def test_create_never_overwrites_existing_checkpoint(self):
        self.snapshot_at(0)
        original = (self.anchor / "manifest.json").read_bytes()
        with self.assertRaisesRegex(core.Rejected, "já existe"):
            snapshot.create_snapshot(self.db, self.key, self.anchor)
        self.assertEqual((self.anchor / "manifest.json").read_bytes(), original)

    @unittest.skipUnless(os.name == "posix", "Unix mode bits required")
    def test_snapshot_and_restored_files_are_private(self):
        self.snapshot_at(0)
        self.assertEqual(stat.S_IMODE(self.anchor.stat().st_mode), 0o700)
        for name in ("snapshot.sqlite", "manifest.json"):
            self.assertEqual(stat.S_IMODE((self.anchor / name).stat().st_mode), 0o600)
        restored = self.root / "restored.sqlite"
        snapshot.recover_snapshot(self.anchor, self.key, restored)
        self.assertEqual(stat.S_IMODE(restored.stat().st_mode), 0o600)

    def test_wrong_key_and_incomplete_package_fail_closed(self):
        self.snapshot_at(0)
        with self.assertRaisesRegex(core.Rejected, "autenticação"):
            snapshot.verify_snapshot(self.anchor, os.urandom(32))
        (self.anchor / "manifest.json").unlink()
        with self.assertRaises(FileNotFoundError):
            snapshot.verify_snapshot(self.anchor, self.key)

    @unittest.skipUnless(os.name == "posix", "symlink behavior is Unix-specific")
    def test_dangling_symlink_is_never_replaced_as_snapshot_destination(self):
        self.anchor.symlink_to(self.root / "nonexistent")
        with self.assertRaisesRegex(core.Rejected, "já existe"):
            snapshot.create_snapshot(self.db, self.key, self.anchor)
        self.assertTrue(self.anchor.is_symlink())

    def test_cli_create_verify_anchor_recover(self):
        command = [sys.executable, "-m", "cerberus.snapshot",
                   "--key", str(self.key_path), "--db", str(self.db)]
        def invoke(*options):
            result = subprocess.run(
                [*command, *map(str, options)], capture_output=True,
                text=True, timeout=12,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

        self.assertEqual(invoke("create", self.anchor)["generation"], 0)
        self.assertEqual(invoke("verify", self.anchor)["generation"], 0)
        self.assertTrue(invoke("anchor", self.anchor)["continuity"])
        new_path = self.root / "recovered.sqlite"
        self.assertEqual(invoke("recover", self.anchor, new_path)["generation"], 0)
        self.assertEqual(core.status(new_path, self.key)["generation"], 0)


if __name__ == "__main__":
    unittest.main()
