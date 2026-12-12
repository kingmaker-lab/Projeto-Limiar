import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash, randomBytes } from 'node:crypto';
import { setTimeout as delay } from 'node:timers/promises';
import { digest, processDocument, receive, snapshot } from './mercurius.mjs';
import { ddl, openDatabase } from './storage.mjs';

function docker(args, input) {
  return execFileSync('docker', args, { input, timeout: 120000 });
}
const text = (...args) => docker(args).toString().trim();
const name = 'hermes-c03-backup-' + randomBytes(8).toString('hex');
const source = name + '-source';
const target = name + '-target';
const password = randomBytes(16).toString('hex');
const options = { engine: 'postgres', schema: 'hermes_' + randomBytes(8).toString('hex') };
const volumes = new Set();
let container = false;
let db;

async function start(volume) {
  text('volume', 'create', volume);
  volumes.add(volume);
  text('run', '-d', '--name', name, '-e', 'POSTGRES_PASSWORD=' + password,
    '-p', '127.0.0.1::5432', '-v', volume + ':/var/lib/postgresql/data', 'postgres:17');
  container = true;
  const port = text('port', name, '5432/tcp').split(':').at(-1);
  assert.match(port, /^\d+$/);
  process.env.HERMES_DATABASE_URL = 'postgresql://postgres:' + password + '@127.0.0.1:' + port + '/postgres';
  for (let attempt = 0; attempt < 60; attempt++) {
    try {
      text('exec', name, 'pg_isready', '-h', '127.0.0.1', '-U', 'postgres');
      return await openDatabase(options);
    } catch (error) {
      if (attempt === 59) throw error;
      await delay(500);
    }
  }
}

async function server() {
  const [version] = await db.rows('SHOW server_version_num');
  assert.match(version.server_version_num, /^17[0-9]{4}$/);
  const [identity] = await db.rows('SELECT system_identifier::text AS id FROM pg_control_system()');
  return { version: version.server_version_num, id: identity.id };
}

const legacy = { id: 'SYN-LEGACY', kind: 'NFE', gross: 1234, discount: 34, declaredNet: 1200 };
const decimal = { id: 'SYN-DECIMAL', kind: 'CTE', amountVersion: 'decimal-v1', gross: '1.0050', discount: '0', declaredNet: 101 };
const finalized = { ...decimal, id: 'SYN-DECIMAL-FINAL', declaredNet: 100 };
const later = { ...decimal, id: 'SYN-AFTER-BACKUP' };
try {
  db = await start(source);
  const origin = await server();
  await db.exec('CREATE SCHEMA ' + options.schema);
  await db.exec(ddl);
  for (const doc of [legacy, decimal, finalized]) assert.equal(await receive(db, doc), 'RECEIVED');
  assert.equal(await processDocument(db, legacy.id), 'OK');
  assert.equal(await processDocument(db, finalized.id), 'NET_MISMATCH');
  const atBackup = await snapshot(db);
  const payloadQuery = 'SELECT id, payload, fingerprint FROM journal ORDER BY id COLLATE "C"';
  const originalPayloads = await db.rows(payloadQuery);

  const backup = docker(['exec', name, 'pg_dump', '-U', 'postgres', '-d', 'postgres',
    '--format=custom', '--schema=' + options.schema]);
  assert.equal(backup.subarray(0, 5).toString(), 'PGDMP');
  assert.equal(await receive(db, later), 'RECEIVED');
  assert.equal(await processDocument(db, later.id), 'OK');
  assert.equal((await snapshot(db)).results.some(row => row.id === later.id), true);
  await db.close();
  db = undefined;
  text('rm', '-f', name);
  container = false;
  text('volume', 'rm', source);
  volumes.delete(source);
  assert(!text('volume', 'ls', '-q').split('\n').includes(source));

  db = await start(target);
  const replacement = await server();
  assert.notEqual(replacement.id, origin.id);
  assert.equal(replacement.version, origin.version);
  assert.deepEqual(await db.rows('SELECT nspname FROM pg_namespace WHERE nspname=$1', [options.schema]), []);
  docker(['exec', '-i', name, 'pg_restore', '-U', 'postgres', '-d', 'postgres',
    '--single-transaction', '--exit-on-error'], backup);
  const restored = await snapshot(db);
  assert.deepEqual(restored, atBackup);
  assert.deepEqual(await db.rows(payloadQuery), originalPayloads);
  assert.equal(restored.journal.some(row => row.id === later.id), false);
  for (const doc of [legacy, decimal, finalized]) assert.equal(await receive(db, doc), 'DUPLICATE');
  assert.equal(await processDocument(db, legacy.id), 'ALREADY_FINALIZED');
  assert.equal(await processDocument(db, finalized.id), 'ALREADY_FINALIZED');
  assert.equal(await processDocument(db, decimal.id), 'OK');
  assert.equal(await processDocument(db, decimal.id), 'ALREADY_FINALIZED');
  await db.close();
  db = await openDatabase(options);
  const final = await snapshot(db);
  assert.deepEqual(final.journal, restored.journal.map(row =>
    row.id === decimal.id ? { ...row, state: 'ACCEPTED' } : row));
  assert.deepEqual(final.results.filter(row => row.id === decimal.id), [{ id: decimal.id, code: 'OK' }]);
  assert.deepEqual(final.audit.filter(row => row.id === decimal.id), [
    { id: decimal.id, stage: 1, event: 'RECEIVED' },
    { id: decimal.id, stage: 2, event: 'ACCEPTED' },
  ]);
  assert.deepEqual(final.results.filter(row => row.id !== decimal.id), restored.results);
  assert.deepEqual(final.audit.filter(row => row.id !== decimal.id), restored.audit.filter(row => row.id !== decimal.id));
  assert.deepEqual(await db.rows(payloadQuery), originalPayloads);
  const evidence = { sourceVolumeRemoved: true, freshCluster: true, postBackupCommitAbsent: true,
    payloadsPreserved: true, atBackup, restored, final, replay: 'ALREADY_FINALIZED' };
  console.log(JSON.stringify({ status: 'PASS', postgresVersionNum: origin.version,
    backupBytes: backup.length, backupSha256: createHash('sha256').update(backup).digest('hex'),
    evidence, evidence_sha256: digest(evidence) }, null, 2));
} finally {
  try { await db?.close(); } finally {
    try { if (container) text('rm', '-f', name); } finally {
      for (const volume of volumes) text('volume', 'rm', volume);
    }
  }
}
