import assert from 'node:assert/strict';
import { fork } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { once } from 'node:events';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { ddl, openDatabase } from './storage.mjs';
import { digest, fixture, processDocument, receive, snapshot } from './mercurius.mjs';

export async function hardCrash(options, id) {
  const worker = fork(fileURLToPath(new URL('./crash-worker.mjs', import.meta.url)),
    [JSON.stringify({ options, id })], { stdio: ['ignore', 'ignore', 'ignore', 'ipc'], execArgv: [] });
  const exit = once(worker, 'exit');
  const timer = setTimeout(() => worker.kill('SIGKILL'), 10000);
  timer.unref();
  try {
    const event = await Promise.race([once(worker, 'message'), exit.then(() => null)]);
    assert.equal(event?.[0], 'uncommitted-result-written', 'Must reach the injected boundary before kill');
    assert.equal(worker.kill('SIGKILL'), true);
    const [code, signal] = await exit;
    assert.equal(code, null);
    assert.equal(signal, 'SIGKILL');
  } finally {
    clearTimeout(timer);
    if (worker.exitCode === null && worker.signalCode === null) worker.kill('SIGKILL');
  }
}

export async function runPilot(engine = 'sqlite', seed = '2301') {
  if (!/^[0-9]{1,9}$/.test(seed)) throw new Error('Seed must contain one to nine digits');
  if (!['sqlite', 'postgres'].includes(engine)) throw new Error('Expected sqlite or postgres');
  if (engine === 'postgres' && !process.env.HERMES_DATABASE_URL) throw new Error('Set HERMES_DATABASE_URL outside the repository');
  const dir = await mkdtemp(join(tmpdir(), 'hermes-'));
  const options = { engine, file: join(dir, 'trial.db'), schema: 'hermes_' + randomBytes(8).toString('hex') };
  let db;
  let created = false;
  try {
    db = await openDatabase({ ...options, create: true });
    created = true;
    await db.exec(ddl);
    const valid = fixture(seed, 'VALID');
    const interrupted = fixture(seed, 'CRASH', 'CTE');
    const invalid = { ...fixture(seed, 'INVALID'), declaredNet: 1 };

    assert.equal(await receive(db, valid), 'RECEIVED');
    assert.equal(await processDocument(db, valid.id), 'OK');
    const beforeDuplicate = await snapshot(db);
    assert.equal(await receive(db, { ...valid }), 'DUPLICATE');
    assert.equal(await receive(db, { ...valid, declaredNet: 1 }), 'KEY_CONFLICT');
    assert.equal(await processDocument(db, valid.id), 'ALREADY_FINALIZED');
    assert.deepEqual(await snapshot(db), beforeDuplicate);

    assert.equal(await receive(db, invalid), 'RECEIVED');
    assert.equal(await processDocument(db, invalid.id), 'NET_MISMATCH');
    assert.equal(await receive(db, interrupted), 'RECEIVED');
    await db.close();
    db = undefined;
    await hardCrash(options, interrupted.id);
    db = await openDatabase(options);
    const afterCrash = await snapshot(db);
    assert.equal(afterCrash.journal.find(row => row.id === interrupted.id)?.state, 'RECEIVED');
    assert.equal(afterCrash.results.some(row => row.id === interrupted.id), false);
    assert.deepEqual(afterCrash.audit.filter(row => row.id === interrupted.id), [
      { id: interrupted.id, stage: 1, event: 'RECEIVED' },
    ]);
    assert.equal(await processDocument(db, interrupted.id), 'OK');
    assert.equal(await processDocument(db, interrupted.id), 'ALREADY_FINALIZED');

    const final = await snapshot(db);
    assert.deepEqual(final.journal.map(row => row.state).sort(), ['ACCEPTED', 'ACCEPTED', 'REJECTED']);
    assert.equal(final.results.length, 3);
    assert.equal(final.audit.length, 6);
    const scenarios = {
      C01_valid: 'PASS',
      C04_duplicate_and_key_conflict: 'PASS',
      C07_sigkill_and_resume: 'PASS',
      control_divergent_document: 'PASS',
    };
    const evidence = { seed, scenarios, afterCrash, final };
    return { experiment: 'HERMES-EXP-001 / Mercurius pilot', engine, ...evidence, evidence_sha256: digest(evidence) };
  } finally {
    try {
      if (engine === 'postgres' && created) {
        db ??= await openDatabase(options);
        await db.drop();
      }
    } finally {
      try { await db?.close(); } finally { await rm(dir, { recursive: true, force: true }); }
    }
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const [engine, seed] = process.argv.slice(2);
    console.log(JSON.stringify(await runPilot(engine, seed), null, 2));
  } catch (error) {
    // Do not serialize connection details on remote failures.
    console.error('Mercurius failed:', error.code ?? error.name);
    if (error instanceof assert.AssertionError) console.error(error.message);
    process.exitCode = 1;
  }
}
