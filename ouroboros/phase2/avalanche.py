"""Exact bit avalanche and pairwise independence on the 16-bit domain."""
import json
from array import array
from itertools import combinations
from math import ceil, log

from .baseline.feistel16 import expand_key
from .lab import KEY, SIZE
from .rounds import advance


def planes(table, width):
    """Bit x in plane j equals output bit j at input x."""
    packed = [bytearray((len(table) + 7) // 8) for _ in range(width)]
    for x, value in enumerate(table):
        mask = 1 << (x % 8)
        for j, row in enumerate(packed):
            if value & (1 << j):
                row[x // 8] |= mask
    return [int.from_bytes(row, "little") for row in packed]


def measure(table, width):
    n = 1 << width
    if len(table) != n:
        raise ValueError("expected full input domain")
    outputs = planes(table, width)
    domain_mask = (1 << n) - 1
    rows = []
    for i in range(width):
        shift = 1 << i
        # Keep only x with bit i clear, one representative per unordered pair.
        representatives = domain_mask // ((1 << shift) + 1)
        flips = [(y ^ (y >> shift)) & representatives for y in outputs]
        counts = [f.bit_count() for f in flips]
        joint = [(flips[j] & flips[k]).bit_count() for j,k in combinations(range(width), 2)]
        rows.append({"input_bit": i, "flip_counts": counts, "joint_counts": joint})
    return rows


def campaign():
    table = array("H", range(SIZE))
    pairs = SIZE // 2
    rounds = []
    for number, key in enumerate(expand_key(KEY), 1):
        advance(table, key)
        rows = measure(table, 16)
        sac = max(abs(c / pairs - 0.5) for row in rows for c in row["flip_counts"])
        bic = max(abs(joint / pairs - row["flip_counts"][a] * row["flip_counts"][b] / pairs**2)
                  for row in rows for (a,b),joint in zip(combinations(range(16),2), row["joint_counts"]))
        rounds.append({"round": number, "max_sac_error": sac, "max_abs_covariance": bic, "rows": rows})
    return {"key": f"{KEY:08x}", "pairs_per_input_bit": pairs, "joint_order": list(combinations(range(16),2)),
            "rounds": rounds}


def sufficient_sample(metrics, tolerance, alpha=0.01):
    """Simultaneous Hoeffding bound for predeclared means of iid Bernoulli trials."""
    if metrics < 1 or not 0 < tolerance < 1 or not 0 < alpha < 1:
        raise ValueError("invalid design")
    return ceil(log(2 * metrics / alpha) / (2 * tolerance**2))


if __name__ == "__main__":
    print(json.dumps(campaign(), separators=(",", ":")))
