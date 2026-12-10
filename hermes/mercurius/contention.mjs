import assert from 'node:assert/strict';
import { fork } from 'node:child_process';
import { once } from 'node:events';
import { fileURLToPath } from 'node:url';
import { snapshot } from './mercurius.mjs';

export async function verifyContention(db, options, doc) {
  const workers = [];
  const deadline = AbortSignal.timeout(15000);
  try {
    for (let i = 0; i < 2; i++) {
      const child = fork(fileURLToPath(new URL('./contention-worker.mjs', import.meta.url)),
        [JSON.stringify({ options, doc })], { execArgv: [] });
      const exited = once(child, 'exit');
      exited.catch(() => {});
      workers.push({ child, exited });
    }
    const listen = ({ child, exited }) => Promise.race([
      once(child, 'message', { signal: deadline }).then(([message]) => message),
      exited.then(([code, signal]) => { throw new Error(`Contention worker exited early (${code ?? signal})`); }),
    ]);
    assert.deepEqual(await Promise.all(workers.map(listen)), ['ready', 'ready']);
    const results = workers.map(listen);
    workers.forEach(({ child }) => child.send('start'));
    const responses = await Promise.all(results);
    assert.deepEqual(await Promise.all(workers.map(({ exited }) => exited)), [[0, null], [0, null]]);
    const receipts = responses.map(response => response.receipt).sort();
    const outcomes = responses.map(response => response.result).sort();
    assert.deepEqual(receipts, ['DUPLICATE', 'RECEIVED']);
    assert.deepEqual(outcomes, ['ALREADY_FINALIZED', 'OK']);
    const observed = await snapshot(db);
    assert.equal(observed.journal.find(row => row.id === doc.id)?.state, 'ACCEPTED');
    assert.deepEqual(observed.results.filter(row => row.id === doc.id), [{ id: doc.id, code: 'OK' }]);
    assert.deepEqual(observed.audit.filter(row => row.id === doc.id), [
      { id: doc.id, stage: 1, event: 'RECEIVED' }, { id: doc.id, stage: 2, event: 'ACCEPTED' },
    ]);
    return { receipts, outcomes };
  } finally {
    for (const { child } of workers) {
      if (child.exitCode === null && child.signalCode === null) child.kill('SIGKILL');
    }
    await Promise.allSettled(workers.map(({ exited }) => exited));
  }
}
