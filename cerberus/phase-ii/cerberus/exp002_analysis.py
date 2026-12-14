"""Offline interpretation for EXP-CER-II-002 JSON. No performance claims from CI.

Matched within (requested MiB, repetition). Bootstrap intervals are printed only
for 10+ repeated matched trials; small pilot samples remain descriptive.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import random
import statistics

from .exp002 import EXPERIMENT, POLICIES

MEASURES = (
    "snapshot_work_cpu_ms",
    "snapshot_work_wall_ms",
    "snapshot_bytes_generated",
    "process_write_bytes_delta",
    "service_probe_p95_ms",
    "service_probe_p99_ms",
    "rpo_revisions",
    "rto_proxy_ms",
)


def _median(values):
    values = [value for value in values if value is not None]
    return statistics.median(values) if values else None


def _percentile(values, p):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * p / 100) - 1)]


def paired_ci(deltas, *, seed=2301, bootstrap=2000):
    """Deterministic bootstrap CI for the median of paired differences."""
    if len(deltas) < 10:
        return None
    rng = random.Random(seed)
    n = len(deltas)
    medians = [
        statistics.median(deltas[rng.randrange(n)] for _ in range(n))
        for _ in range(bootstrap)
    ]
    return [_percentile(medians, 2.5), _percentile(medians, 97.5)]


def _design_keys(design):
    if type(design) is not dict:
        raise ValueError("missing EXP-002 design")
    sizes, policies = design.get("sizes_mib"), design.get("policies")
    repetitions, steps = design.get("repetitions"), design.get("steps")
    step_seconds, seed = design.get("virtual_step_seconds"), design.get("seed")
    if (type(sizes) is not list or not sizes or len(sizes) > 64
            or any(type(n) is not int or not 1 <= n <= 64 for n in sizes)
            or len(set(sizes)) != len(sizes)
            or type(policies) is not list or not policies or len(policies) > len(POLICIES)
            or any(type(p) is not str or p not in POLICIES for p in policies)
            or len(set(policies)) != len(policies)
            or type(repetitions) is not int or not 1 <= repetitions <= 100
            or type(steps) is not int or not 1 <= steps <= 500
            or type(step_seconds) is not int or step_seconds < 1
            or type(seed) is not int):
        raise ValueError("invalid EXP-002 design")
    if (type(design.get("rpo_budget_revisions")) is not int
            or design["rpo_budget_revisions"] != 8
            or type(design.get("rpo_budget_virtual_seconds")) is not int
            or design["rpo_budget_virtual_seconds"] != 900):
        raise ValueError("invalid EXP-002 recovery budget")
    return {(size, repeat, policy)
            for size in sizes for repeat in range(repetitions) for policy in policies}


def _validate_recovery(row, design):
    for name in ("steps", "seed", "virtual_step_seconds", "fault_generation"):
        expected = design["steps" if name == "fault_generation" else name]
        if type(row.get(name)) is not int or row[name] != expected:
            raise ValueError("trial does not match design: " + name)
    if type(row.get("service_probe_errors")) is not int or row["service_probe_errors"] < 0:
        raise ValueError("invalid service probe error count")
    if type(row.get("recovery_succeeded")) is not bool or type(row.get("rpo_budget_met")) is not bool:
        raise ValueError("invalid recovery or RPO status")
    required = ("last_snapshot_generation", "rpo_revisions", "rpo_virtual_seconds", "rto_proxy_ms")
    if not all(name in row for name in required):
        raise ValueError("missing recovery evidence")
    snapshot, revisions, seconds, rto = (row[name] for name in required)
    recovered = row["recovery_succeeded"]
    if snapshot is not None and (type(snapshot) is not int or not 0 <= snapshot <= row["fault_generation"]):
        raise ValueError("invalid snapshot generation")
    if row["policy"] == "baseline" and (recovered or snapshot is not None):
        raise ValueError("baseline cannot report a snapshot or successful recovery")
    if not recovered:
        if revisions is not None or seconds is not None or rto is not None or row["rpo_budget_met"]:
            raise ValueError("no recovery requires null RPO/RTO and a failed budget")
        return
    if snapshot is None:
        raise ValueError("successful recovery requires a snapshot generation")
    estimate = row["fault_generation"] - snapshot
    elapsed = estimate * row["virtual_step_seconds"]
    if (type(revisions) is not int or revisions != estimate
            or type(seconds) is not int or seconds != elapsed or rto is None):
        raise ValueError("inconsistent generation, RPO or RTO evidence")
    budget = (estimate <= design["rpo_budget_revisions"] and
              elapsed <= design["rpo_budget_virtual_seconds"])
    if row["rpo_budget_met"] != budget:
        raise ValueError("RPO status conflicts with recovered state")


def analyze(report, *, comparator="fixed-5m"):
    if (type(report) is not dict or type(report.get("schema_version")) is not int
            or report["schema_version"] != 1
            or report.get("experiment") != EXPERIMENT
            or type(report.get("observations")) is not list
            or not report["observations"]):
        raise ValueError("unsupported EXP-CER-II-002 report")
    design = report.get("design")
    expected = _design_keys(design)
    observations = report["observations"]
    by_key = {}
    for row in observations:
        if type(row) is not dict:
            raise ValueError("invalid trial")
        try:
            size, repeat, policy = (
                row["size_mib_requested"], row["repeat"], row["policy"]
            )
            if (type(size) is not int or size < 1 or type(repeat) is not int
                    or repeat < 0 or type(policy) is not str):
                raise ValueError("invalid trial identity")
            if any(
                (row.get(measure) is not None and (
                    type(row[measure]) not in (int, float)
                    or row[measure] < 0 or row[measure] > (1 << 63) - 1
                    or not math.isfinite(row[measure])
                ))
                for measure in MEASURES
            ):
                raise ValueError("invalid numeric metric")
            _validate_recovery(row, design)
        except KeyError as exc:
            raise ValueError("missing trial field: " + str(exc)) from exc
        key = (size, repeat, policy)
        if key in by_key:
            raise ValueError("duplicate trial")
        if key not in expected:
            raise ValueError("trial was not declared in the design")
        by_key[key] = row
    missing = expected - by_key.keys()
    if missing:
        raise ValueError(f"incomplete EXP-002 design matrix: {len(missing)} missing trial(s)")

    groups = {}
    for (size, repeat, policy), row in by_key.items():
        groups.setdefault((size, policy), []).append(row)

    summaries = []
    for (size, policy), rows in sorted(groups.items()):
        summary = {
            "size_mib": size, "policy": policy,
            "repetitions_observed": len(rows),
            "recovery_successes": sum(row["recovery_succeeded"] for row in rows),
            "rpo_budget_passes": sum(row["rpo_budget_met"] for row in rows),
            "rpo_budget_passed_all": all(row["rpo_budget_met"] for row in rows),
            "total_service_probe_errors": sum(
                row["service_probe_errors"] for row in rows
            ),
        }
        for measure in MEASURES:
            summary[measure + "_median"] = _median(
                [row.get(measure) for row in rows]
            )
            summary[measure + "_samples"] = sum(
                row.get(measure) is not None for row in rows
            )
        summaries.append(summary)

    # The matched contrasts follow exact same size and repetition ID.
    # If a comparator was omitted in a custom campaign, skip that size.
    sizes = sorted({size for size, _, _ in by_key})
    contrasts = []
    for size in sizes:
        policies = sorted({policy for s, _, policy in by_key if s == size})
        if comparator not in policies:
            continue
        for policy in policies:
            if policy == comparator:
                continue
            repeats = sorted({
                repeat for s, repeat, p in by_key if s == size and p == policy
            } & {
                repeat for s, repeat, p in by_key if s == size and p == comparator
            })
            if not repeats:
                continue
            row = {
                "size_mib": size, "policy": policy, "comparator": comparator,
                "matched_repetitions": len(repeats),
                "all_rpo_budget_pass": all(
                    by_key[(size, repeat, policy)]["rpo_budget_met"]
                    for repeat in repeats
                ),
                "comparator_all_rpo_budget_pass": all(
                    by_key[(size, repeat, comparator)]["rpo_budget_met"]
                    for repeat in repeats
                ),
            }
            for i, measure in enumerate(MEASURES):
                deltas = []
                for repeat in repeats:
                    own = by_key[(size, repeat, policy)].get(measure)
                    base = by_key[(size, repeat, comparator)].get(measure)
                    if own is not None and base is not None:
                        deltas.append(own - base)
                row[measure + "_delta_median"] = _median(deltas)
                row[measure + "_paired_samples"] = len(deltas)
                row[measure + "_delta_ci95"] = paired_ci(
                    deltas, seed=2301 + 31 * size + i,
                )
            contrasts.append(row)

    return {
        "schema_version": 1,
        "experiment": "EXP-CER-II-002",
        "analysis": "descriptive matched contrasts; CI only for >=10 pairs",
        "environment": report.get("environment"),
        "design": design,
        "design_trials": {"expected": len(expected), "observed": len(by_key)},
        "summaries": summaries,
        "paired_contrasts": contrasts,
    }


def write_analysis(report, directory):
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    (directory / "analysis.json").write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8",
    )
    for name, rows in (
        ("summary.csv", report["summaries"]),
        ("contrasts.csv", report["paired_contrasts"]),
    ):
        if not rows:
            continue
        with (directory / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            for row in rows:
                writer.writerow({
                    key: json.dumps(value) if isinstance(value, list) else value
                    for key, value in row.items()
                })


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Offline and non-causal interpretation of CERBERUS EXP-002",
    )
    parser.add_argument("report", type=Path)
    parser.add_argument("--comparator", default="fixed-5m")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        with args.report.open(encoding="utf-8") as source:
            report = json.load(source)
        analyzed = analyze(report, comparator=args.comparator)
        write_analysis(analyzed, args.output_dir)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps({
        "summary_rows": len(analyzed["summaries"]),
        "contrast_rows": len(analyzed["paired_contrasts"]),
        "output": str(args.output_dir),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
