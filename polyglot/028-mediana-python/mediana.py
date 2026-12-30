"""Verify matched offline latency samples and summarize paired differences."""
import json
import re
import sys

MAX_ROWS = 10000
FIELDS = {"pair", "position", "arm", "workload", "checksum", "elapsed_ns"}
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
DIGEST = re.compile(r"[0-9a-f]{64}")


def no_duplicates(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k] = v
    return result


def twice_p50(values):
    """Exact median times two (integer half-nanoseconds are representable)."""
    ordered = sorted(values)
    n = len(ordered)
    return ordered[(n - 1) // 2] + ordered[n // 2]


def summarize(stream):
    pairs = {}
    workload = None
    for i, raw in enumerate(iter(lambda: stream.readline(4097), b"")):
        if len(raw) > 4096 or i >= MAX_ROWS:
            raise ValueError("input budget exceeded")
        row = json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicates)
        if type(row) is not dict or row.keys() != FIELDS:
            raise ValueError("invalid schema")
        if any(type(row[k]) is not str or TOKEN.fullmatch(row[k]) is None
               for k in ("pair", "workload")):
            raise ValueError("invalid identifier")
        if type(row["checksum"]) is not str or DIGEST.fullmatch(row["checksum"]) is None:
            raise ValueError("invalid SHA-256")
        ns, pos = row["elapsed_ns"], row["position"]
        if type(ns) is not int or not 0 < ns <= 10**15:
            raise ValueError("invalid latency")
        if type(pos) is not int or pos not in (1, 2) or row["arm"] not in ("A", "B"):
            raise ValueError("invalid arm or position")
        workload = workload or row["workload"]
        if row["workload"] != workload:
            raise ValueError("mixed workloads")
        group = pairs.setdefault(row["pair"], {})
        if pos in group:
            raise ValueError("duplicate pair position")
        group[pos] = row
    a, b, delta = [], [], []
    orders = {"AB": 0, "BA": 0}
    for group in pairs.values():
        if len(group) != 2:
            raise ValueError("incomplete pair")
        first, second = group[1], group[2]
        order = first["arm"] + second["arm"]
        if order not in orders or first["checksum"] != second["checksum"]:
            raise ValueError("pair mismatch")
        orders[order] += 1
        row_a, row_b = (first, second) if order == "AB" else (second, first)
        a.append(row_a["elapsed_ns"])
        b.append(row_b["elapsed_ns"])
        delta.append(b[-1] - a[-1])
    if not a or orders["AB"] != orders["BA"]:
        raise ValueError("empty or unbalanced design")
    return {"pairs": len(a), "rows": 2 * len(a), "order_counts": orders,
            "workload": workload, "p50_a_twice_ns": twice_p50(a),
            "p50_b_twice_ns": twice_p50(b),
            "p50_paired_b_minus_a_twice_ns": twice_p50(delta),
            "b_faster": sum(d < 0 for d in delta), "ties": delta.count(0)}


def main():
    args = sys.argv[1:]
    if args == ["--help"]:
        print("Uso: python3 mediana.py [--json] < pares.jsonl")
        return 0
    if args == ["--version"]:
        print("mediana 0.1.0")
        return 0
    if args not in ([], ["--json"]):
        print("mediana: argumento invalido", file=sys.stderr)
        return 1
    try:
        result = summarize(sys.stdin.buffer)
    except OSError:
        print("mediana: input read failed", file=sys.stderr)
        return 3
    except (ValueError, RecursionError):
        print("mediana: invalid evidence; no summary emitted", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
