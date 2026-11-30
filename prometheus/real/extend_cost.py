"""Repete o teste com cargas mais altas e os sete cronogramas já registrados."""
import csv
import sys
from pathlib import Path

import continuous


if __name__ == '__main__':
    continuous.PASSES = (256, 384)
    with (continuous.ROOT/'continuous-n4020/events.csv').open() as f:
        rows = list(csv.DictReader(f))
    schedules = [[float(r['offset_s']) for r in rows if int(r['round']) == rep]
                 for rep in range(continuous.ROUNDS)]
    continuous.main(Path(sys.argv[1]).resolve(), schedules)
