"""Verify source hashes, exact analysis and bounds without re-running any trial."""
import hashlib
import json
from pathlib import Path
import tempfile

from analyze import output
from bound import verify_new
from trial import check

for path in [Path('cloud/smoke'),Path('cloud/pilot')]:
    meta = json.loads((path/'meta.json').read_text())
    for name,sha in meta['sources'].items():
        check(sha==hashlib.sha256(Path(name).read_bytes()).hexdigest(),name)
    with tempfile.TemporaryDirectory() as tmp:
        report=output(path,Path(tmp))
        for n in ['summary.json','pairs.csv']:
            check((Path(tmp)/n).read_bytes()==(path/n).read_bytes(),n)
    verify_new(path/'raw.jsonl')
    print(path,'OK',report['protected_trials'],'trials',report['protected_retries'],'retries')
