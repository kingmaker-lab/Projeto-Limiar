"""EXP-CER-II-002 | Recovery costs and thresholds (offline / local loopback).

Experimental runner ONLY. Uses the existing AEGIS/ATLAS/PHOENIX and snapshot
contracts unchanged; does not schedule or alter backups on a real installation.
All data is synthetic and all databases are created in temporary directories.
"""
import argparse
from collections import Counter
from contextlib import closing
import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import platform
import random
import shutil
import socket
import sqlite3
import tempfile
import threading
import time

from . import core, service, snapshot


EXPERIMENT = "EXP-CER-II-002"
POLICIES = (
    "baseline", "fixed-5m", "fixed-15m", "fixed-60m",
    "revisions-5", "revisions-10", "adaptive",
)
PROFILES = {
    "smoke": {"sizes": (1,), "steps": 12, "repetitions": 1},
    "pilot": {"sizes": (1, 8, 32), "steps": 24, "repetitions": 3},
    "full": {"sizes": (1, 8, 32), "steps": 60, "repetitions": 30},
}


def percentile(values, percentage):
    """Nearest-rank percentile; do not infer a distribution from sparse data."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * percentage / 100) - 1)]


def sampled_rss_kib():
    """Linux current RSS sample. NOT a continuously measured peak."""
    try:
        with open("/proc/self/status", encoding="ascii") as stream:
            for line in stream:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return None


def process_write_bytes():
    """Linux /proc/self/io write_bytes; unavailable elsewhere."""
    try:
        with open("/proc/self/io", encoding="ascii") as stream:
            for line in stream:
                if line.startswith("write_bytes:"):
                    return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return None


def cpu_model():
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as stream:
            for line in stream:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except (OSError, ValueError, IndexError):
        pass
    return platform.processor() or "unavailable"


def policy_due(policy, *, step, last_step, unsaved_revisions,
               last_snapshot_ms, step_seconds=60,
               max_age_seconds=900, max_unsaved_revisions=8,
               min_age_seconds=120, assumed_rebuild_ms_per_revision=5):
    """Return due based only on virtual timeline + observed previous backup cost.

    The rebuild cost parameter is a SCENARIO ASSUMPTION, not a measurement.
    No snapshots for baseline. Fixed and count policies implement their literal
    cadence. Adaptive has hard caps on age/revision count and an economic proxy.
    """
    if policy not in POLICIES:
        raise ValueError("unknown snapshot policy")
    if min(step, last_step, unsaved_revisions) < 0 or step < last_step:
        raise ValueError("invalid virtual timeline")
    age = (step - last_step) * step_seconds
    if policy == "baseline":
        return False
    if policy.startswith("fixed-"):
        return age >= int(policy.split("-")[1].removesuffix("m")) * 60
    if policy.startswith("revisions-"):
        return unsaved_revisions >= int(policy.split("-")[1])
    if (age >= max_age_seconds or
            unsaved_revisions >= max_unsaved_revisions):
        return True
    return (age >= min_age_seconds and
            unsaved_revisions * assumed_rebuild_ms_per_revision
            >= last_snapshot_ms)


def prepare_db(database, key, target_mib):
    """Real SQLite payload (not a synthetic sleep), no production records."""
    core.initialize(database, key)
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("CREATE TABLE payload_pad (id INTEGER PRIMARY KEY, data BLOB NOT NULL)")
        payload_bytes = max(1, target_mib * 1024 * 1024 - 16384)
        db.execute("INSERT INTO payload_pad VALUES (1, zeroblob(?))", (payload_bytes,))
    return database.stat().st_size


def probe_once(address):
    """Real local TCP admission + PING/PONG; no external network."""
    started = time.perf_counter_ns()
    with socket.create_connection(address, timeout=2) as client:
        client.settimeout(2)
        with client.makefile("rb") as stream:
            admitted = json.loads(stream.readline())
            if admitted.get("status") != 200:
                raise RuntimeError("service denied admission: " + str(admitted))
            client.sendall(b"PING\n")
            response = json.loads(stream.readline())
            if response != {"status": 200, "response": "PONG"}:
                raise RuntimeError("invalid PING/PONG response: " + str(response))
    return (time.perf_counter_ns() - started) / 1_000_000


class ServiceMonitor:
    """A single concurrent loopback observer, stopped before fault injection."""

    def __init__(self, database, key, interval_ms=10):
        if interval_ms < 1:
            raise ValueError("probe interval must be >=1 ms")
        self.server = service.PolicyService(0, database, key)
        self.address = self.server.server_address
        self.interval = interval_ms / 1000
        self.stop = threading.Event()
        self.latencies = []
        self.failures = []
        self.worker = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.01},
            daemon=True,
        )
        self.prober = threading.Thread(target=self._probe_loop, daemon=True)

    def _probe_loop(self):
        while not self.stop.is_set():
            try:
                self.latencies.append(probe_once(self.address))
            except (OSError, ValueError, RuntimeError) as exc:
                self.failures.append(type(exc).__name__)
            self.stop.wait(self.interval)

    def __enter__(self):
        self.worker.start()
        try:
            # Fail early if the service cannot start or answer at all.
            probe_once(self.address)
            self.prober.start()
        except BaseException:
            self.server.shutdown()
            self.server.server_close()
            self.worker.join(timeout=3)
            raise
        return self

    def __exit__(self, exc_type, exc, tb):
        self.stop.set()
        self.prober.join(timeout=5)
        self.server.shutdown()
        self.server.server_close()
        self.worker.join(timeout=5)


def confirmed_recovery(checkpoint, key, output_database):
    """Operational RTO proxy: verify + restore + first successful TCP PONG."""
    started = time.perf_counter_ns()
    anchor = snapshot.verify_snapshot(checkpoint, key)
    snapshot.recover_snapshot(checkpoint, key, output_database)
    restored = core.status(output_database, key)
    if restored["generation"] != anchor["generation"]:
        raise AssertionError("recovered generation differs from snapshot")
    with service.PolicyService(0, output_database, key) as server:
        worker = threading.Thread(
            target=server.serve_forever, kwargs={"poll_interval": 0.01},
            daemon=True,
        )
        worker.start()
        try:
            probe_once(server.server_address)
        finally:
            server.shutdown()
            worker.join(timeout=5)
    elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
    return {"generation": restored["generation"], "rto_proxy_ms": elapsed_ms}


def run_trial(*, policy, size_mib, steps, repeat, seed, step_seconds=60,
              probe_interval_ms=10, retention=3,
              assumed_rebuild_ms_per_revision=5.0):
    if policy not in POLICIES:
        raise ValueError("unknown policy")
    if not 1 <= size_mib <= 64 or not 1 <= steps <= 500:
        raise ValueError("size_mib and steps exceed experimental caps")
    if not 1 <= retention <= 10 or step_seconds < 1:
        raise ValueError("invalid retention or virtual step")
    if not math.isfinite(assumed_rebuild_ms_per_revision) or assumed_rebuild_ms_per_revision < 0:
        raise ValueError("rebuild scenario cost must be nonnegative")

    with tempfile.TemporaryDirectory(prefix="limiar-cerberus-002-") as temp:
        root = Path(temp)
        database = root / "active.sqlite"
        key = os.urandom(32)
        source_size = prepare_db(database, key, size_mib)
        checkpoint_root = root / "checkpoints"
        checkpoint_root.mkdir(mode=0o700)
        checkpoints = []
        last_step = 0
        last_backup_ms = 0.0
        checkpoints_created = 0
        cumulative_backup_ms = 0.0
        cumulative_backup_cpu_ms = 0.0
        cumulative_backup_bytes = 0
        apply_ms = []
        rss_samples = []
        rss_samples.append(sampled_rss_kib())
        io_before = process_write_bytes()
        started = time.perf_counter_ns()
        cpu_started = time.process_time_ns()

        def take_snapshot(step):
            nonlocal last_step, last_backup_ms, checkpoints_created
            nonlocal cumulative_backup_ms, cumulative_backup_cpu_ms
            nonlocal cumulative_backup_bytes
            target = checkpoint_root / ("checkpoint-%04d" % step)
            t0 = time.perf_counter_ns()
            c0 = time.process_time_ns()
            created = snapshot.create_snapshot(database, key, target)
            verified = snapshot.verify_snapshot(target, key)
            if created["generation"] != step or verified["generation"] != step:
                raise AssertionError("snapshot generation mismatch")
            package_bytes = sum(
                file.stat().st_size for file in target.iterdir() if file.is_file()
            )
            cumulative_backup_bytes += package_bytes
            checkpoints.append((step, target))
            if len(checkpoints) > retention:
                _, old = checkpoints.pop(0)
                shutil.rmtree(old)
            last_backup_ms = (time.perf_counter_ns() - t0) / 1_000_000
            cumulative_backup_ms += last_backup_ms
            cumulative_backup_cpu_ms += (time.process_time_ns() - c0) / 1_000_000
            checkpoints_created += 1
            rss_samples.append(sampled_rss_kib())
            last_step = step

        if policy != "baseline":
            take_snapshot(0)  # Same initial recoverable generation for every policy.

        # The admitted workload never switches to maintenance mode.
        with ServiceMonitor(database, key, interval_ms=probe_interval_ms) as monitor:
            for step in range(1, steps + 1):
                # Synthetic but fully authenticated revisions on the real DB.
                policy_data = {
                    "maintenance": False, "max_connections": 100 + step % 20,
                }
                envelope = core.seal(key, step - 1, policy_data)
                t0 = time.perf_counter_ns()
                applied = core.apply(database, key, envelope)
                apply_ms.append((time.perf_counter_ns() - t0) / 1_000_000)
                if applied["generation"] != step:
                    raise AssertionError("unexpected revision")
                if policy_due(
                    policy, step=step, last_step=last_step,
                    unsaved_revisions=step-last_step,
                    last_snapshot_ms=last_backup_ms,
                    step_seconds=step_seconds,
                    assumed_rebuild_ms_per_revision=assumed_rebuild_ms_per_revision,
                ):
                    take_snapshot(step)
            sample_latencies = list(monitor.latencies)
            sample_errors = list(monitor.failures)

        workload_finished = time.perf_counter_ns()
        live_generation = core.status(database, key)["generation"]
        assert live_generation == steps
        recoverable = bool(checkpoints)
        snapshot_generation = checkpoints[-1][0] if recoverable else None
        rpo_revisions = steps - snapshot_generation if recoverable else None
        rpo_virtual_seconds = rpo_revisions * step_seconds if recoverable else None

        # Fault is deterministic, destructive ONLY in a private TemporaryDirectory.
        # Close the service first so no connection uses the removed DB.
        database.unlink()
        if recoverable:
            recovered = confirmed_recovery(
                checkpoints[-1][1], key, root / "recovered.sqlite",
            )
            if recovered["generation"] != snapshot_generation:
                raise AssertionError("recovery did not reach checkpoint generation")
            rto_proxy_ms = recovered["rto_proxy_ms"]
        else:
            rto_proxy_ms = None

        total_wall_ms = (time.perf_counter_ns() - started) / 1_000_000
        cpu_total_ms = (time.process_time_ns() - cpu_started) / 1_000_000
        io_after = process_write_bytes()
        rss_samples.append(sampled_rss_kib())
        retained_bytes = sum(
            sum(f.stat().st_size for f in d.iterdir() if f.is_file())
            for _, d in checkpoints
        )
        latencies = list(sample_latencies)
        return {
            "policy": policy, "size_mib_requested": size_mib,
            "db_bytes_initial": source_size, "steps": steps,
            "repeat": repeat, "seed": seed,
            "virtual_step_seconds": step_seconds,
            "snapshots_created": checkpoints_created,
            "snapshots_retained": len(checkpoints),
            "snapshot_bytes_generated": cumulative_backup_bytes,
            "snapshot_bytes_retained": retained_bytes,
            "snapshot_work_wall_ms": round(cumulative_backup_ms, 4),
            "snapshot_work_cpu_ms": round(cumulative_backup_cpu_ms, 4),
            "apply_samples": len(apply_ms),
            "apply_p95_ms": percentile(apply_ms, 95) if len(apply_ms) >= 20 else None,
            "workload_wall_ms": round(
                (workload_finished-started)/1_000_000, 4
            ),
            "total_wall_ms": round(total_wall_ms, 4),
            "cpu_total_ms": round(cpu_total_ms, 4),
            "process_write_bytes_delta": (
                io_after - io_before
                if io_after is not None and io_before is not None else None
            ),
            "rss_kib_max_sampled": max(
                (value for value in rss_samples if value is not None),
                default=None,
            ),
            "service_probes": len(latencies),
            "service_probe_errors": len(sample_errors),
            "service_probe_error_types": dict(Counter(sample_errors)),
            "service_probe_p95_ms": percentile(latencies, 95) if len(latencies) >= 20 else None,
            "service_probe_p99_ms": percentile(latencies, 99) if len(latencies) >= 100 else None,
            "last_snapshot_generation": snapshot_generation,
            "fault_generation": steps,
            "recovery_succeeded": recoverable,
            "rpo_revisions": rpo_revisions,
            "rpo_virtual_seconds": rpo_virtual_seconds,
            "rto_proxy_ms": rto_proxy_ms,
            "rpo_budget_met": (
                rpo_revisions is not None and rpo_revisions <= 8
                and rpo_virtual_seconds <= 900
            ),
        }


def validate_settings(*, sizes, steps, repetitions, interval_ms):
    if not sizes or any(not 1 <= size <= 64 for size in sizes):
        raise ValueError("sizes must be 1..64 MiB")
    if not 1 <= steps <= 500 or not 1 <= repetitions <= 100:
        raise ValueError("steps or repetitions out of bounds")
    if not 1 <= interval_ms <= 10000:
        raise ValueError("probe interval must be 1..10000 ms")


def run_campaign(*, sizes=(1,), steps=12, repetitions=1,
                 policies=POLICIES, seed=2301, probe_interval_ms=10,
                 step_seconds=60, assumed_rebuild_ms_per_revision=5.0):
    validate_settings(sizes=sizes, steps=steps, repetitions=repetitions,
                      interval_ms=probe_interval_ms)
    if len(set(policies)) != len(policies) or not policies or any(
        policy not in POLICIES for policy in policies
    ):
        raise ValueError("invalid or repeated policies")
    observations = []
    for size_mib in sizes:
        for repeat in range(repetitions):
            order = list(policies)
            random.Random(seed + size_mib * 1009 + repeat).shuffle(order)
            for policy in order:
                observations.append(run_trial(
                    policy=policy, size_mib=size_mib,
                    steps=steps, repeat=repeat, seed=seed,
                    probe_interval_ms=probe_interval_ms,
                    step_seconds=step_seconds,
                    assumed_rebuild_ms_per_revision=assumed_rebuild_ms_per_revision,
                ))
    return {
        "schema_version": 1,
        "experiment": EXPERIMENT,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "system": platform.platform(),
            "machine": platform.machine(),
            "cpu_model": cpu_model(),
            "python": platform.python_version(),
            "sqlite": sqlite3.sqlite_version,
        },
        "design": {
            "policies": list(policies), "sizes_mib": list(sizes),
            "steps": steps, "repetitions": repetitions,
            "seed": seed, "virtual_step_seconds": step_seconds,
            "probe_interval_ms": probe_interval_ms,
            "retained_snapshots_per_trial": 3,
            "adaptive_assumed_rebuild_ms_per_revision": assumed_rebuild_ms_per_revision,
            "rpo_budget_revisions": 8,
            "rpo_budget_virtual_seconds": 900,
            "probe_percentiles_require_n": {"p95": 20, "p99": 100},
            "rto_scope": "verify + recover + status + successful local TCP PING/PONG",
            "failure_point": "after final apply and optional due snapshot",
        },
        "observations": observations,
    }


def write_report(report, directory):
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    json_path = directory / "results.json"
    csv_path = directory / "trials.csv"
    json_path.write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8",
    )
    rows = report["observations"]
    if rows:
        # Nested error types have their own JSON representation in the CSV.
        with csv_path.open("w", newline="", encoding="utf-8") as output:
            fieldnames = list(rows[0])
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow({
                    key: json.dumps(value, sort_keys=True)
                    if isinstance(value, dict) else value
                    for key, value in row.items()
                })
    return [str(json_path), str(csv_path)]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="CERBERUS recovery-cost campaign, synthetic local-only",
    )
    parser.add_argument("--profile", choices=tuple(PROFILES), default="smoke")
    parser.add_argument("--sizes", help="comma-separated MiB sizes (1..64)")
    parser.add_argument("--steps", type=int)
    parser.add_argument("--repetitions", type=int)
    parser.add_argument("--policies", help="comma-separated strategy names")
    parser.add_argument("--seed", type=int, default=2301)
    parser.add_argument("--probe-interval-ms", type=int, default=10)
    parser.add_argument("--assumed-rebuild-ms-per-revision", type=float, default=5.0)
    parser.add_argument("--output-dir", type=Path,
                        help="new directory for JSON and CSV report")
    args = parser.parse_args(argv)
    profile = PROFILES[args.profile]
    try:
        sizes = (
            tuple(int(v) for v in args.sizes.split(","))
            if args.sizes is not None else profile["sizes"]
        )
        strategies = (
            tuple(args.policies.split(",")) if args.policies is not None else POLICIES
        )
        report = run_campaign(
            sizes=sizes, steps=args.steps if args.steps is not None else profile["steps"],
            repetitions=args.repetitions if args.repetitions is not None else profile["repetitions"],
            policies=strategies, seed=args.seed,
            probe_interval_ms=args.probe_interval_ms,
            assumed_rebuild_ms_per_revision=args.assumed_rebuild_ms_per_revision,
        )
    except (ValueError, AssertionError, sqlite3.Error, OSError) as exc:
        parser.error(str(exc))
    if args.output_dir:
        try:
            outputs = write_report(report, args.output_dir)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        report["output_files"] = outputs
    print(json.dumps(report, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
