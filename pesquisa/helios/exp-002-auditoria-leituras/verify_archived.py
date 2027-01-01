"""Offline byte-for-byte verification of the archived cloud smoke."""
import gzip, hashlib, json, shutil, tempfile
from pathlib import Path
from analyze import output
from read_coverage import audit
here=Path(__file__).resolve().parent
measurement=here/'measurement'
meta=json.loads((measurement/'meta.json').read_text())
for name,digest in meta['sources'].items():
    assert hashlib.sha256((here/name).read_bytes()).hexdigest()==digest, name
with tempfile.TemporaryDirectory() as directory:
    dest=Path(directory)
    shutil.copyfile(measurement/'meta.json',dest/'meta.json')
    rows=sorted((measurement/'rows').glob('*.jsonl.gz'))
    assert len(rows)==len(meta['schedule'])
    (dest/'raw.jsonl').write_bytes(b''.join(gzip.decompress(p.read_bytes()) for p in rows))
    results=output(dest,dest)
    for name in ('pairs.csv','summary.json'):
        assert (dest/name).read_bytes()==(measurement/name).read_bytes(),name
    assert (json.dumps(audit(dest),indent=2)+'\n').encode()==(measurement/'read-coverage.json').read_bytes()
    assert results['protected_trials']==6 and results['protected_events']==1800
    assert results['protected_reads']==18000 and results['protected_retries']==3
    assert all(results[k]==0 for k in ('missing','unexpected','excess_protected'))
    assert results['positive_extra']==[61]
print('OK: hashes, reconstruction, complete trace, analysis and reports.')
