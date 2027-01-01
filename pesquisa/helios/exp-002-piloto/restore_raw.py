#!/usr/bin/env python3
"""Restore original raw JSONL files from lossless gzip rows."""
from pathlib import Path
import gzip, hashlib
base = Path(__file__).resolve().parent
for name, count in (("pilot", 37), ("smoke", 7)):
    folder = base / "cloud" / name
    rows = sorted((folder / "rows").glob("*.jsonl.gz"))
    expected = [f"{i:02d}.jsonl.gz" for i in range(count)]
    if [r.name for r in rows] != expected:
        raise ValueError(f"Invalid row set: {name}")
    data = b"".join(gzip.decompress(r.read_bytes()) for r in rows)
    relative = f"./cloud/{name}/raw.jsonl"
    digest = next(s.split()[0] for s in (base/"SHA256SUMS").read_text().splitlines() if s.split()[1] == relative)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Invalid original hash: {name}")
    target=folder/"raw.jsonl"
    if target.exists() and target.read_bytes() != data:
        raise ValueError(f"Refusing overwrite: {target}")
    target.write_bytes(data)
    print(name, count, digest)
