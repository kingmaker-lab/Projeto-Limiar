import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

// Immutable synthetic reports already tracked in the archive. These are byte
// hashes, not a signature or a statement about a remote service's freshness.
export const archive = Object.freeze({
  sqlite: { name: 'sqlite-2301.json', sha256: 'a9a624587b5cdba97323332e5beaa277a15aa7f5a3e57254a9420ea84a2d6c33' },
  postgres: { name: 'postgresql-17-local-2301.json', sha256: 'd80f6529366202afc4c5ce7d5ff3c78d705c518e1b227c3ca2b1d9d360b95c14' },
  render: { name: 'render-postgresql-17-2301.json', sha256: '63fc5f6db168a8ccbee2c4530c5c342b73f0e574773953668833b99132e461f8' },
  c03Sqlite: { name: 'c03-parity-sqlite.json', sha256: 'ded4d7b8d8a2b98ec23cb86a64572a5b3dbe25280a806d6f2d346c5066e6541a' },
  c03Postgres: { name: 'c03-parity-postgres.json', sha256: '6635c0b6246be21ecf4ee4207a1708434d1f5409e69856706d930410fba9cb2a' },
  restart: { name: 'c03-server-recovery.json', sha256: '57e029284b4b0a0cd4367382705b0dff59c4261ab631ea1abb11b524366f4edf' },
  restore: { name: 'c03-backup-restore.json', sha256: '6284c663e7bff3c4c9c8bd624f3130071c1043d317a4fee919fa08efbaa83caa' },
  restoreRepeat: { name: 'c03-backup-restore-repeat.json', sha256: 'd48855a1592067e2e29b0faca9fb4d6aa70fa584c89c7be975e12762bf8863e7' },
});

const hex64 = /^[0-9a-f]{64}$/;
const sha256 = data => createHash('sha256').update(data).digest('hex');
const digestEvidence = proof => sha256(JSON.stringify(proof));

function checkDigest(report, proof, label) {
  assert(proof && typeof proof === 'object' && !Array.isArray(proof), label + ': evidence missing');
  assert.match(report.evidence_sha256, hex64, label + ': evidence digest missing or malformed');
  const actual = digestEvidence(proof);
  assert.equal(actual, report.evidence_sha256, label + ': evidence digest does not match');
  return actual;
}

function pilotEvidence(report, engine) {
  assert.equal(report.engine, engine);
  assert.equal(report.seed, '2301');
  const { seed, scenarios, afterCrash, final } = report;
  assert.deepEqual(scenarios, {
    C01_valid: 'PASS',
    C04_duplicate_and_key_conflict: 'PASS',
    C07_sigkill_and_resume: 'PASS',
    control_divergent_document: 'PASS',
  }, engine + ': unexpected pilot scenarios');
  return { seed, scenarios, afterCrash, final };
}

function countSnapshot(s) {
  return { journal: s.journal.length, results: s.results.length, audit: s.audit.length };
}

function checkSingleResume(before, final, replay) {
  const id = 'SYN-DECIMAL';
  assert.equal(before.journal.filter(row => row.id === id && row.state === 'RECEIVED').length, 1);
  assert.equal(before.results.some(row => row.id === id), false);
  assert.deepEqual(before.audit.filter(row => row.id === id), [{ id, stage: 1, event: 'RECEIVED' }]);
  assert.deepEqual(final.journal, before.journal.map(row =>
    row.id === id ? { ...row, state: 'ACCEPTED' } : row));
  assert.deepEqual(final.results.filter(row => row.id === id), [{ id, code: 'OK' }]);
  assert.deepEqual(final.results.filter(row => row.id !== id), before.results);
  assert.deepEqual(final.audit.filter(row => row.id === id), [
    { id, stage: 1, event: 'RECEIVED' }, { id, stage: 2, event: 'ACCEPTED' },
  ]);
  assert.deepEqual(final.audit.filter(row => row.id !== id), before.audit.filter(row => row.id !== id));
  assert.equal(replay, 'ALREADY_FINALIZED');
}

function verifyRestore(report) {
  assert.equal(report.status, 'PASS');
  assert.match(report.postgresVersionNum, /^17[0-9]{4}$/);
  assert(Number.isSafeInteger(report.backupBytes) && report.backupBytes > 0, 'backup size missing');
  assert.match(report.backupSha256, hex64, 'recorded backup digest missing');
  const e = report.evidence;
  const digest = checkDigest(report, e, 'C03 restore');
  for (const k of ['sourceVolumeRemoved', 'freshCluster', 'postBackupCommitAbsent', 'payloadsPreserved']) {
    assert.equal(e[k], true, 'C03 restore claim: ' + k);
  }
  assert.deepEqual(e.atBackup, e.restored, 'restored snapshot differs from backup point');
  for (const snapshot of [e.restored, e.final]) {
    assert.equal(snapshot.journal.some(row => row.id === 'SYN-AFTER-BACKUP'), false,
      'post-backup document leaked into recovered journal');
  }
  checkSingleResume(e.restored, e.final, e.replay);
  return digest;
}

export function verifyReports(reports) {
  const { sqlite, postgres, render, c03Sqlite, c03Postgres, restart, restore, restoreRepeat } = reports;
  const se = pilotEvidence(sqlite, 'sqlite');
  const pe = pilotEvidence(postgres, 'postgres');
  const pilot = checkDigest(sqlite, se, 'SQLite pilot');
  assert.equal(checkDigest(postgres, pe, 'PostgreSQL pilot'), pilot);
  assert.deepEqual(se, pe, 'pilot evidence differs between engines');

  // This archived response does not include snapshots: compare its summary
  // with the independently recomputed local evidence, not its own digest.
  assert.equal(render.status, 'passed');
  assert.equal(render.experiment, 'HERMES-EXP-001');
  assert.deepEqual(render.engines, ['sqlite', 'postgres']);
  assert.equal(render.seed, pe.seed);
  assert.deepEqual(render.scenarios, pe.scenarios);
  assert.equal(render.evidence_sha256, pilot, 'Render summary digest does not match local evidence');
  assert.equal(render.persistedResults, pe.final.results.length);
  assert.equal(render.auditEvents, pe.final.audit.length);
  assert.match(render.revision, /^[0-9a-f]{40}$/);
  assert.equal(new Date(render.verifiedAt).toISOString(), render.verifiedAt);

  for (const [report, engine] of [[c03Sqlite, 'sqlite'], [c03Postgres, 'postgres']]) {
    assert.equal(report.status, 'PASS');
    assert.equal(report.environment.engine, engine);
    assert.equal(report.evidence.mismatches, 0);
    assert.equal(report.evidence.checkedDocuments, 3 * report.evidence.oracleInputs);
  }
  const parity = checkDigest(c03Sqlite, c03Sqlite.evidence, 'C03 SQLite parity');
  assert.equal(checkDigest(c03Postgres, c03Postgres.evidence, 'C03 PostgreSQL parity'), parity);
  assert.deepEqual(c03Sqlite.evidence, c03Postgres.evidence);

  assert.equal(restart.status, 'PASS');
  assert.match(restart.server_version_num, /^17[0-9]{4}$/);
  const re = restart.evidence;
  const restartDigest = checkDigest(restart, re, 'C03 restart');
  assert.equal(re.postmasterRestarted, true);
  assert.equal(re.serverExitCode, 137);
  assert.equal(re.synchronousCommit, 'on');
  assert.equal(re.fsync, 'on');
  assert.deepEqual(re.beforeCrash, re.afterCrash, 'before/after restart snapshots differ');
  checkSingleResume(re.afterCrash, re.final, re.replay);

  const restored = verifyRestore(restore);
  assert.equal(verifyRestore(restoreRepeat), restored);
  assert.deepEqual(restore.evidence, restoreRepeat.evidence, 'restore rounds have unequal semantic evidence');

  return {
    mode: 'offline_archived_reports', verifiedReports: Object.keys(archive).length,
    recomputedEvidenceDigests: Object.keys(archive).length - 1,
    archivedRenderSummary: { verifiedAt: render.verifiedAt, evidenceDigest: pilot, matchedLocalEvidence: true },
    c03Parity: { evidenceDigest: parity, checkedDocuments: c03Sqlite.evidence.checkedDocuments },
    c03Restart: { evidenceDigest: restartDigest, afterRestart: countSnapshot(re.afterCrash), final: countSnapshot(re.final) },
    c03Restore: {
      evidenceDigest: restored, rounds: 2, point: countSnapshot(restore.evidence.restored),
      final: countSnapshot(restore.evidence.final), binaryBackupVerified: false,
    },
    liveDatabaseChecked: false,
  };
}

export async function readPinnedReports(read, base) {
  const pairs = await Promise.all(Object.entries(archive).map(async ([id, { name, sha256: expected }]) => {
    const bytes = await read(new URL(name, base));
    assert.equal(sha256(bytes), expected, name + ': archived file byte digest does not match');
    return [id, JSON.parse(bytes.toString('utf8'))];
  }));
  return Object.fromEntries(pairs);
}

export async function verifyArchive(read = readFile, base = new URL('./results/', import.meta.url)) {
  return verifyReports(await readPinnedReports(read, base));
}

if (process.argv[1] && import.meta.url.startsWith('file:') && fileURLToPath(import.meta.url) === resolve(process.argv[1])) {
  // No DB library import, env lookup, server, network, or subprocess.
  console.log(JSON.stringify(await verifyArchive(), null, 2));
}
