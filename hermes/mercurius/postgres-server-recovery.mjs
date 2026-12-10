import assert from 'node:assert/strict';
import { execFileSync, fork } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { once } from 'node:events';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import { digest, processDocument, receive, snapshot } from './mercurius.mjs';
import { ddl, openDatabase } from './storage.mjs';

const docker = (...args) => execFileSync('docker', args, { encoding: 'utf8', timeout: 120000 }).trim();
const suffix = randomBytes(8).toString('hex');
const container = 'hermes-c03-' + suffix;
const options = { engine: 'postgres', schema: 'hermes_' + suffix };
const password = randomBytes(16).toString('hex');
let created = false;
let db;
let worker;

async function connect() {
  for (let attempt = 0; attempt < 60; attempt++) {
    try {
      docker('exec', container, 'pg_isready', '-h', '127.0.0.1', '-U', 'postgres');
      const port = docker("port", container, "5432/tcp").split(":").at(-1);
      assert.match(port, /^\d+$/);
      process.env.HERMES_DATABASE_URL = "postgresql://postgres:" + password + "@127.0.0.1:" + port + "/postgres";
      return await openDatabase(options);
    } catch (error) {
      if (attempt === 59) throw error;
      await delay(500);
    }
  }
}

try {
  docker('run', '-d', '--name', container, '-e', 'POSTGRES_PASSWORD=' + password,
    '-p', '127.0.0.1::5432', 'postgres:17');
  created = true;
  db = await connect();
  await db.exec('CREATE SCHEMA ' + options.schema);
  await db.exec(ddl);
  const [version] = await db.rows('SHOW server_version_num');
  assert.match(version.server_version_num, /^17[0-9]{4}$/);
  const [fsync] = await db.rows('SHOW fsync');
  const [commit] = await db.rows('SHOW synchronous_commit');
  assert.deepEqual([fsync.fsync, commit.synchronous_commit], ['on', 'on']);
  const started = async () => (await db.rows('SELECT pg_postmaster_start_time()::text AS started'))[0].started;
  const beforeStart = await started();

  const legacy = { id: 'SYN-LEGACY', kind: 'NFE', gross: 1234, discount: 34, declaredNet: 1200 };
  const decimal = { id: 'SYN-DECIMAL', kind: 'CTE', amountVersion: 'decimal-v1', gross: '1.0050', discount: '0', declaredNet: 101 };
  assert.equal(await receive(db, legacy), 'RECEIVED');
  assert.equal(await processDocument(db, legacy.id), 'OK');
  assert.equal(await receive(db, decimal), 'RECEIVED');
  const beforeCrash = await snapshot(db);
  await db.close();
  db = undefined;

  worker = fork(fileURLToPath(new URL('./crash-worker.mjs', import.meta.url)),
    [JSON.stringify({ options, id: decimal.id })], { stdio: ['ignore', 'ignore', 'ignore', 'ipc'], execArgv: [] });
  const exited = once(worker, 'exit');
  const ready = await Promise.race([
    once(worker, 'message', { signal: AbortSignal.timeout(15000) }).then(([message]) => message),
    exited.then(() => null),
  ]);
  assert.equal(ready, 'uncommitted-result-written');
  docker('kill', '--signal=KILL', container);
  const exit = docker('inspect', '-f', '{{.State.Running}} {{.State.ExitCode}}', container);
  assert.equal(exit, 'false 137');
  worker.kill();
  await exited;
  docker('start', container);

  db = await connect();
  assert.notEqual(await started(), beforeStart);
  const afterCrash = await snapshot(db);
  assert.deepEqual(afterCrash, beforeCrash);
  assert.equal(await receive(db, decimal), 'DUPLICATE');
  assert.equal(await processDocument(db, decimal.id), 'OK');
  assert.equal(await processDocument(db, decimal.id), 'ALREADY_FINALIZED');
  assert.equal(await receive(db, legacy), 'DUPLICATE');
  await db.close();
  db = await connect();
  const final = await snapshot(db);
  assert.deepEqual(final.journal, beforeCrash.journal.map(row => ({ ...row, state: 'ACCEPTED' })));
  assert.deepEqual(final.results, [{ id: decimal.id, code: 'OK' }, { id: legacy.id, code: 'OK' }]);
  assert.deepEqual(final.audit, [
    { id: decimal.id, stage: 1, event: 'RECEIVED' }, { id: decimal.id, stage: 2, event: 'ACCEPTED' },
    { id: legacy.id, stage: 1, event: 'RECEIVED' }, { id: legacy.id, stage: 2, event: 'ACCEPTED' },
  ]);
  const evidence = { serverExitCode: 137, postmasterRestarted: true, synchronousCommit: commit.synchronous_commit,
    fsync: fsync.fsync, beforeCrash, afterCrash, final, replay: 'ALREADY_FINALIZED' };
  console.log(JSON.stringify({ status: 'PASS', ...version, evidence, evidence_sha256: digest(evidence) }, null, 2));
} finally {
  if (worker && worker.exitCode === null && worker.signalCode === null) worker.kill();
  try { await db?.close(); } finally {
    if (created) docker('rm', '-f', '-v', container);
  }
}
