import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { digest, processDocument, receive, snapshot } from './mercurius.mjs';
import { hardCrash } from './pilot.mjs';
import { ddl, openDatabase } from './storage.mjs';

const [engine = "sqlite", ...extraArgs] = process.argv.slice(2);
assert(extraArgs.length === 0 && ["sqlite", "postgres"].includes(engine), "Expected sqlite or postgres");
if (engine === "postgres") assert(process.env.HERMES_DATABASE_URL, "Set HERMES_DATABASE_URL");

const cases = Array.from({ length: 1001 }, (_, i) => ({
  gross: '1.' + String(i).padStart(4, '0'),
  discount: '1.0000',
}));
cases.push({ gross: '9.9950', discount: '0' }, { gross: '100000.0000', discount: '0.0050' });
const nets: string[] = JSON.parse(execFileSync('go',
  ['run', fileURLToPath(new URL('./oracle.go', import.meta.url)), 'decimal'],
  { input: JSON.stringify(cases), encoding: 'utf8', timeout: 120000 }));
assert.equal(nets.length, cases.length);

const dir = await mkdtemp(join(tmpdir(), 'mercurius-decimal-'));
const options = { engine, file: join(dir, 'journal.db'), schema: 'hermes_' + randomBytes(8).toString('hex') };
let db;
let created = false;
try {
  db = await openDatabase({ ...options, create: true });
  created = true;
  await db.exec(ddl);
  const versionQuery = engine === 'sqlite' ? 'SELECT sqlite_version() AS version' : 'SHOW server_version_num';
  const [version] = await db.rows(versionQuery);
  if (engine === 'postgres') assert.match(version.server_version_num, /^17[0-9]{4}$/);
  // Seed the original on-disk payload and audit shape before invoking the current API.
  const legacyFinal = '{"id":"SYN-OLD-FINAL","kind":"NFE","gross":1234,"discount":34,"declaredNet":1200}';
  const legacyPending = '{"id":"SYN-OLD-PENDING","kind":"CTE","gross":1234,"discount":34,"declaredNet":1200}';
  for (const payload of [legacyFinal, legacyPending]) {
    const { id } = JSON.parse(payload);
    await db.rows("INSERT INTO journal VALUES ($1,$2,$3,'RECEIVED')", [id, digest(payload), payload]);
    await db.rows("INSERT INTO audit VALUES ($1,1,'RECEIVED')", [id]);
  }
  await db.exec("INSERT INTO result VALUES ('SYN-OLD-FINAL','OK'); UPDATE journal SET state='ACCEPTED' WHERE id='SYN-OLD-FINAL'; INSERT INTO audit VALUES ('SYN-OLD-FINAL',2,'ACCEPTED');");
  await db.close();
  db = undefined;
  db = await openDatabase(options);
  const legacyBefore = await snapshot(db);
  assert.equal(await receive(db, JSON.parse(legacyFinal)), 'DUPLICATE');
  assert.equal(await processDocument(db, 'SYN-OLD-FINAL'), 'ALREADY_FINALIZED');
  assert.deepEqual(await snapshot(db), legacyBefore);
  assert.equal(await processDocument(db, 'SYN-OLD-PENDING'), 'OK');

  const checks = [];
  for (const [i, amounts] of cases.entries()) {
    assert.match(nets[i], /^\d+\.\d{2}$/);
    const cents = Number(nets[i].replace('.', ''));
    for (const delta of [-1, 0, 1]) {
      const id = 'SYN-DEC-' + i + '-' + (delta + 1);
      const doc = { ...amounts, id, kind: i % 2 ? 'NFE' : 'CTE', amountVersion: 'decimal-v1', declaredNet: cents + delta };
      assert.equal(await receive(db, doc), 'RECEIVED');
      checks.push({ id, ...amounts, oracleNet: nets[i], declaredNet: doc.declaredNet, expected: delta === 0 ? 'OK' : 'NET_MISMATCH' });
    }
  }
  const trip = { id: 'SYN-DEC-CRASH', kind: 'NFE', amountVersion: 'decimal-v1', gross: '1.005', discount: '0', declaredNet: 101 };
  assert.equal(await receive(db, trip), 'RECEIVED');
  assert.equal(await receive(db, { ...trip, gross: '1.0050', discount: '-0.0000' }), 'DUPLICATE');
  assert.equal(await receive(db, { ...trip, gross: '1.0051' }), 'KEY_CONFLICT');
  assert.equal(await receive(db, { id: trip.id, kind: trip.kind, gross: 101, discount: 0, declaredNet: 101 }), 'KEY_CONFLICT');
  const invalid = { ...trip, id: 'SYN-DEC-INVALID', discount: '-0.0001' };
  const unknown = { ...trip, id: 'SYN-DEC-UNKNOWN', kind: 'OTHER' };
  for (const [doc, expected] of [[invalid, 'INVALID_AMOUNTS'], [unknown, 'UNKNOWN_KIND']] as const) {
    assert.equal(await receive(db, doc), 'RECEIVED');
    assert.equal(await processDocument(db, doc.id), expected);
  }
  await assert.rejects(receive(db, { ...trip, gross: '1.00501' }), /fractional digits/);
  await assert.rejects(receive(db, { ...trip, gross: '100000.0001' }), /magnitude/);
  const beforeCrash = await snapshot(db);
  await db.close();
  db = undefined;
  await hardCrash(options, trip.id);
  db = await openDatabase(options);
  assert.deepEqual(await snapshot(db), beforeCrash);
  assert.equal(await processDocument(db, trip.id), 'OK');
  assert.equal(await processDocument(db, trip.id), 'ALREADY_FINALIZED');
  for (const check of checks) assert.equal(await processDocument(db, check.id), check.expected, check.id);
  await db.close();
  db = undefined;
  db = await openDatabase(options);

  const final = await snapshot(db);
  const byId = new Map(final.results.map(row => [row.id, row.code]));
  const states = new Map(final.journal.map(row => [row.id, row.state]));
  const audit = new Map(final.audit.map(row => [row.id + ':' + row.stage, row.event]));
  const expectedCodes = new Map(checks.map(check => [check.id, check.expected]));
  expectedCodes.set('SYN-OLD-FINAL', 'OK');
  expectedCodes.set('SYN-OLD-PENDING', 'OK');
  expectedCodes.set(trip.id, 'OK');
  expectedCodes.set(invalid.id, 'INVALID_AMOUNTS');
  expectedCodes.set(unknown.id, 'UNKNOWN_KIND');
  assert.equal(final.journal.length, expectedCodes.size);
  assert.equal(final.results.length, expectedCodes.size);
  assert.equal(final.audit.length, 2 * expectedCodes.size);
  for (const [id, expected] of expectedCodes) {
    const state = expected === 'OK' ? 'ACCEPTED' : 'REJECTED';
    assert.equal(byId.get(id), expected, id);
    assert.equal(states.get(id), state, id);
    assert.equal(audit.get(id + ':1'), 'RECEIVED', id);
    assert.equal(audit.get(id + ':2'), state, id);
  }
  for (const payload of [legacyFinal, legacyPending]) {
    const [saved] = await db.rows('SELECT payload, fingerprint FROM journal WHERE id=$1', [JSON.parse(payload).id]);
    assert.deepEqual(saved, { payload, fingerprint: digest(payload) });
  }
  const evidence = {
    oracleInputs: cases.length,
    checkedDocuments: checks.length,
    acceptedAtOracleNet: cases.length,
    rejectedAdjacentDeclarations: 2 * cases.length,
    mismatches: 0,
    journal: final.journal.length, results: final.results.length, audit: final.audit.length,
    legacy: { finalizedPreserved: true, pendingResumed: true, originalPayloadsPreserved: true },
    idempotency: { normalizedReplay: 'DUPLICATE', changedAmount: 'KEY_CONFLICT', changedVersion: 'KEY_CONFLICT' },
    crash: { partialResultRolledBack: true, resumedCode: byId.get(trip.id) },
    examples: checks.filter(check => /^(SYN-DEC-(49|50|51|1001|1002)-)/.test(check.id)),
    final_sha256: digest(final),
  };
  console.log(JSON.stringify({ scenario: 'C03 persisted parity', status: 'PASS', environment: { node: process.version, engine, ...version },
    evidence, evidence_sha256: digest(evidence) }, null, 2));
} finally {
  try {
    if (engine === "postgres" && created) {
      db ??= await openDatabase(options);
      await db.drop();
    }
  } finally {
    try { await db?.close(); } finally { await rm(dir, { recursive: true, force: true }); }
  }
}
