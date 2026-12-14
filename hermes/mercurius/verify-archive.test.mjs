import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { readPinnedReports, verifyArchive, verifyReports } from './verify-archive.mjs';

const base = new URL('./results/', import.meta.url);
const pinned = await readPinnedReports(readFile, base);
const digest = value => createHash('sha256').update(JSON.stringify(value)).digest('hex');

test('eight archived files, seven local digests, two restore rounds verified offline', async () => {
  const x = await verifyArchive(readFile, base);
  assert.equal(x.verifiedReports, 8);
  assert.equal(x.recomputedEvidenceDigests, 7);
  assert.equal(x.archivedRenderSummary.matchedLocalEvidence, true);
  assert.equal(x.archivedRenderSummary.verifiedAt, '2026-12-03T18:18:10.212Z');
  assert.equal(x.c03Parity.checkedDocuments, 3009);
  assert.deepEqual(x.c03Restart.afterRestart, { journal: 2, results: 1, audit: 3 });
  assert.deepEqual(x.c03Restart.final, { journal: 2, results: 2, audit: 4 });
  assert.equal(x.c03Restore.rounds, 2);
  assert.deepEqual(x.c03Restore.point, { journal: 3, results: 2, audit: 5 });
  assert.deepEqual(x.c03Restore.final, { journal: 3, results: 3, audit: 6 });
  assert.equal(x.c03Restore.binaryBackupVerified, false);
  assert.equal(x.liveDatabaseChecked, false);
});

test('byte pin catches even a change outside the JSON object', async () => {
  const change = async url => {
    const b = await readFile(url);
    return url.pathname.endsWith('/render-postgresql-17-2301.json')
      ? Buffer.concat([b, Buffer.from('\n')]) : b;
  };
  await assert.rejects(verifyArchive(change, base), /archived file byte digest does not match/);
});

test('missing archived evidence is not silently skipped', async () => {
  const missing = async url => {
    if (url.pathname.endsWith('/c03-backup-restore-repeat.json')) throw Object.assign(new Error('missing repeat'), { code: 'ENOENT' });
    return readFile(url);
  };
  await assert.rejects(verifyArchive(missing, base), { code: 'ENOENT' });
});

test('Render summary cannot report a different digest or outcome count', () => {
  const altered = structuredClone(pinned);
  altered.render.evidence_sha256 = 'f'.repeat(64);
  assert.throws(() => verifyReports(altered), /Render summary digest does not match local evidence/);
  const countChanged = structuredClone(pinned);
  countChanged.render.persistedResults++;
  assert.throws(() => verifyReports(countChanged), { code: 'ERR_ASSERTION' });
});

test('C03 evidence digest is recomputed over the nested report, not echoed', () => {
  const altered = structuredClone(pinned);
  altered.restart.evidence.final.results[0].code = 'NET_MISMATCH';
  assert.throws(() => verifyReports(altered), /C03 restart: evidence digest does not match/);
});

test('recomputing a restore digest cannot validate a duplicate final result', () => {
  const altered = structuredClone(pinned);
  const proof = altered.restore.evidence;
  proof.final.results.push({ id: 'SYN-DECIMAL', code: 'OK' });
  altered.restore.evidence_sha256 = digest(proof);
  assert.throws(() => verifyReports(altered), { code: 'ERR_ASSERTION' });
});

test('recomputing a restore digest does not hide a post-backup row in the restored snapshot', () => {
  const altered = structuredClone(pinned);
  const proof = altered.restore.evidence;
  const after = { id: 'SYN-AFTER-BACKUP', fingerprint: 'f'.repeat(64), state: 'ACCEPTED' };
  proof.atBackup.journal.push(after);
  proof.restored.journal.push(after);
  altered.restore.evidence_sha256 = digest(proof);
  assert.throws(() => verifyReports(altered), /post-backup document leaked/);
});

test('valid individual hashes do not bypass the cross-engine parity check', () => {
  const altered = structuredClone(pinned);
  const proof = altered.c03Postgres.evidence;
  proof.final_sha256 = 'f'.repeat(64);
  altered.c03Postgres.evidence_sha256 = digest(proof);
  assert.throws(() => verifyReports(altered), { code: 'ERR_ASSERTION' });
});
