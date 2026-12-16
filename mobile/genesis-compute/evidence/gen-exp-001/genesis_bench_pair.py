"""Preregistered Genesis CPU/RAM smoke benchmark; JSONL retains every sample."""
import argparse
import hashlib
import json
import os
import platform
from pathlib import Path
import re
import statistics
import subprocess
import time

EXPERIMENT = "GEN-EXP-001"
COMMIT = "ba6f85aec3582c995520e0adf4c1aa7e4ffe59c0"
PAIR_ORDERS = ("AB", "BA", "BA", "AB") * 6
CONFIG = dict(tasks=96, words=262144, seed="42", budget_bytes=4194304)
CHECKSUM = re.compile(r"[0-9a-f]{16}\Z")


def read_or_none(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def cgroup_cpu():
    membership = read_or_none("/proc/self/cgroup")
    candidate = Path("/sys/fs/cgroup")
    for line in (membership or "").splitlines():
        if line.startswith("0::"):
            path = candidate / line[3:].lstrip("/")
            if (path / "cpu.max").is_file():
                candidate = path
                break
    levels = []
    for level in (candidate, *candidate.parents):
        if not (level == Path("/sys/fs/cgroup") or Path("/sys/fs/cgroup") in level.parents):
            break
        levels.append({"level_from_self": len(levels), "cpu_max": read_or_none(level / "cpu.max")})
    return {"quotas": levels, "cpu_stat": read_or_none(candidate / "cpu.stat")}


def run_one(binary, mode, pair, order, phase, position, deadline):
    workers = 1 if mode == "A" else 2
    command = [str(binary), "run", "--tasks", "96", "--words", "262144",
               "--seed", "42", "--budget-bytes", "4194304", "--workers", str(workers)]
    record = {"phase": phase, "pair": pair, "order": order, "position": position, "mode": mode}
    started = time.monotonic()
    result = None
    try:
        remaining = deadline - started
        if remaining <= 0:
            return record | {"valid": False, "error": "experiment_deadline"}
        result = subprocess.run(command, timeout=min(5, remaining), check=False,
                                capture_output=True, text=True)
        row = json.loads(result.stdout)
        expected = CONFIG | {"schema": 1, "sample": 1, "requested_workers": workers,
                            "worker_limit": workers, "peak_workers": workers,
                            "final_workers": workers, "target_ms": 0, "adjustments": 0,
                            "peak_workspace_bytes": CONFIG["words"] * 8 * workers,
                            "batches": CONFIG["tasks"] // workers}
        duration = row.get("elapsed_ms")
        valid = (result.returncode == 0 and all(row.get(k) == v for k, v in expected.items())
                 and bool(CHECKSUM.fullmatch(str(row.get("checksum"))))
                 and type(duration) in (float, int) and 0 < duration < 5000)
        return record | {"valid": valid, "returncode": result.returncode,
                         "outer_wall_ms": round(1000 * (time.monotonic() - started), 3),
                         "measurement": row, "stderr": result.stderr}
    except (OSError, subprocess.TimeoutExpired, ValueError, TypeError, AttributeError) as exc:
        return record | {"valid": False, "error": type(exc).__name__,
                         "returncode": result.returncode if result else None,
                         "stdout": result.stdout if result else None,
                         "stderr": result.stderr if result else None}


def stats(samples):
    q1, _, q3 = statistics.quantiles(samples, n=4, method="inclusive")
    return {"median": round(statistics.median(samples), 6), "q1": round(q1, 6),
            "q3": round(q3, 6), "min": round(min(samples), 6), "max": round(max(samples), 6)}


def summarize(rows):
    pair_rows = [r for r in rows if r["phase"] == "measure"]
    paired = []
    for n, order in enumerate(PAIR_ORDERS, 1):
        rr = [r for r in pair_rows if r["pair"] == n]
        if (len(rr) == 2 and "".join(r["mode"] for r in rr) == order
                and all(r["valid"] for r in rr)
                and len({r["measurement"]["checksum"] for r in rr}) == 1):
            pair = {r["mode"]: r["measurement"] for r in rr}
            paired.append((order, pair))
    assertions = [r for r in rows if r["valid"]]
    checksums = sorted({r["measurement"]["checksum"] for r in assertions})
    complete = (len(paired) == len(PAIR_ORDERS) and len(checksums) == 1
                and len(rows) == len(PAIR_ORDERS) * 2 + 2 and all(r["valid"] for r in rows))
    out = {"complete": complete, "planned_pairs": len(PAIR_ORDERS),
           "validated_pairs": len(paired), "valid_warmups": sum(r["phase"] == "warmup" for r in assertions),
           "checksums": checksums, "matrix_order": list(PAIR_ORDERS)}
    if complete:
        a = [pair["A"]["elapsed_ms"] for _, pair in paired]
        b = [pair["B"]["elapsed_ms"] for _, pair in paired]
        diffs = [y - x for x, y in zip(a, b)]
        ratios = [y / x for x, y in zip(a, b)]
        out |= {"a_internal_ms": stats(a), "b_internal_ms": stats(b),
                "delta_b_minus_a_ms": stats(diffs), "ratio_b_over_a": stats(ratios),
                "b_faster_pairs": sum(y < x for x, y in zip(a, b)),
                "ties": sum(y == x for x, y in zip(a, b)),
                "order_summary": {order: {"pairs": sum(o == order for o, _ in paired),
                                   "delta_b_minus_a_ms": stats([d for d, (o, _) in zip(diffs, paired) if o == order])}
                                  for order in ("AB","BA")}}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path, help="new directory to preserve experiment files")
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    args.output.mkdir()
    model_lines = (read_or_none("/proc/cpuinfo") or "").splitlines()
    model = next((line.partition(":")[2].strip() for line in model_lines
                  if line.startswith("model name")), None)
    meta = {"experiment": EXPERIMENT, "source_commit": COMMIT, "workload": CONFIG,
            "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
            "os": platform.system(), "arch": platform.machine(), "cpu_model": model,
            "visible_logical_cpus": os.cpu_count(), "affinity_cpu_count": len(os.sched_getaffinity(0)),
            "order": list(PAIR_ORDERS), "timeout_per_process_s": 5, "total_deadline_s": 120,
            "warmups": "AB", "cgroup_before": cgroup_cpu()}
    (args.output / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    rows = []
    deadline = time.monotonic() + 120
    with (args.output / "measurements.jsonl").open("x") as ledger:
        for pair, order in enumerate(("AB", *PAIR_ORDERS)):
            for position, mode in enumerate(order, 1):
                row = run_one(binary, mode, pair, order, "measure" if pair else "warmup", position, deadline)
                rows.append(row)
                ledger.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
                ledger.flush()
    summary = summarize(rows) | {"cgroup_after": cgroup_cpu()}
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print(json.dumps(summary, indent=2))
    return 0 if summary["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
