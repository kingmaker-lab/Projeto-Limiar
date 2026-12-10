import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import { cpus, tmpdir } from 'node:os';
import { join } from 'node:path';
import { performance } from 'node:perf_hooks';
import { fileURLToPath } from 'node:url';
import { digest, fixture, processDocument, receive, snapshot } from './mercurius.mjs';
import { runPilot } from './pilot.mjs';
import { verifyContention } from './contention.mjs';
import { ddl, openDatabase } from './storage.mjs';

const [seed = '2301', size = '1000'] = process.argv.slice(2);
const count = Number(size);
assert.match(seed, /^[0-9]{1,9}$/);
assert(Number.isSafeInteger(count) && count >= 10 && count <= 10000, 'Batch size must be 10–10000');

const documents = Array.from({ length: count }, (_, i) => {
  const doc = fixture(seed, String(i), i % 2 ? 'CTE' : 'NFE');
  switch (i % 10) {
    case 0: return { ...doc, declaredNet: 1 };
    case 1: return { ...doc, discount: -1 };
    case 2: return { ...doc, kind: 'OTHER' };
    case 3: return { ...doc, gross: 2147483647, discount: 0, declaredNet: 2147483647 };
    case 4: return { ...doc, gross: 1, discount: 1, declaredNet: 0 };
    default: return doc;
  }
});
const expected: string[] = JSON.parse(execFileSync('go', ['run', fileURLToPath(new URL('./oracle.go', import.meta.url))], {
  input: JSON.stringify(documents),
  encoding: 'utf8',
  timeout: 120000,
}));
assert.equal(expected.length, count);

const dir = await mkdtemp(join(tmpdir(), 'mercurius-batch-'));
const options = { engine: 'sqlite', file: join(dir, 'batch.db') };
let db;
let sqliteVersion;
const codes: string[] = [];
const latency: number[] = [];
let elapsed: number;
let final;
let rollbackEvidence;
let contention;
try {
  db = await openDatabase(options);
  await db.exec(ddl);
  sqliteVersion = (await db.rows('SELECT sqlite_version() AS version'))[0].version;
  const rollbackId = fixture(seed, "ROLLBACK");
  assert.equal(await receive(db, rollbackId), "RECEIVED");
  const beforeFailure = await snapshot(db);
  const injected = new Error("injected failure after result INSERT");
  await assert.rejects(processDocument(db, rollbackId.id, async () => { throw injected; }), error => error === injected);
  rollbackEvidence = await snapshot(db);
  assert.deepEqual(rollbackEvidence, beforeFailure);
  assert.equal(await processDocument(db, rollbackId.id), "OK");
  const started = performance.now();
  for (const doc of documents) {
    const start = performance.now();
    assert.equal(await receive(db, doc), 'RECEIVED');
    codes.push(await processDocument(db, doc.id));
    latency.push(performance.now() - start);
  }
  elapsed = performance.now() - started;
  assert.deepEqual(codes, expected, 'ABAP and Go disagree');

  const doc = documents[0];
  const baseline = await snapshot(db);
  assert.equal(await receive(db, doc), 'DUPLICATE');
  assert.equal(await receive(db, { ...doc, declaredNet: 2 }), 'KEY_CONFLICT');
  assert.deepEqual(await snapshot(db), baseline);

  contention = await verifyContention(db, options, fixture(seed, "CONTENTION"));
  const beforeReopen = await snapshot(db);
  await db.close();
  db = undefined;
  db = await openDatabase(options);
  final = await snapshot(db);
  assert.deepEqual(final, beforeReopen);
  assert.equal(final.journal.length, count + 2);
  assert.equal(final.results.length, count + 2);
  assert.equal(final.audit.length, 2 * (count + 2));
  assert.equal(final.journal.filter(row => row.state === 'RECEIVED').length, 0);
  const byId = new Map(final.results.map(row => [row.id, row.code]));
  const states = new Map(final.journal.map(row => [row.id, row.state]));
  const events = new Map(final.audit.map(row => [JSON.stringify([row.id, row.stage]), row.event]));
  documents.forEach(({ id }, i) => {
    const state = expected[i] === 'OK' ? 'ACCEPTED' : 'REJECTED';
    assert.equal(byId.get(id), expected[i]);
    assert.equal(states.get(id), state);
    assert.equal(events.get(JSON.stringify([id, 1])), 'RECEIVED');
    assert.equal(events.get(JSON.stringify([id, 2])), state);
  });
} finally {
  try { await db?.close(); } finally { await rm(dir, { recursive: true, force: true }); }
}
const peakRssKiB = process.resourceUsage().maxRSS;
latency.sort((a, b) => a - b);
const quantile = (p: number) => latency[Math.ceil(latency.length * p) - 1];
const pilot = await runPilot('sqlite', seed);
const evidence = {
  seed, count,
  cases: { ...pilot.scenarios, C05_two_workers_one_key: "PASS", C06_exception_rollback: "PASS", batch_oracle_parity: 'PASS', batch_reopen_invariants: 'PASS' },
  outcomes: Object.fromEntries([...new Set(codes)].sort().map(code => [code, codes.filter(value => value === code).length])),
  invariants: { journal: final.journal.length, results: final.results.length, audit: final.audit.length, pending: 0, oracleMismatches: 0 },
  contention,
  final_sha256: digest(final),
  recovery: { sha256: pilot.evidence_sha256, afterCrash: pilot.afterCrash, afterRollback: rollbackEvidence },
};
console.log(JSON.stringify({
  experiment: 'HERMES-EXP-001 / Mercurius batch',
  status: 'PASS',
  environment: { node: process.version, platform: process.platform, arch: process.arch, cpu: cpus()[0]?.model, sqlite: sqliteVersion },
  measurements: { elapsedMs: elapsed, documentsPerSecond: count * 1000 / elapsed, p50Ms: quantile(.5), p95Ms: quantile(.95), p99Ms: quantile(.99), peakRssKiB },
  evidence,
  evidence_sha256: digest(evidence),
}, null, 2));
