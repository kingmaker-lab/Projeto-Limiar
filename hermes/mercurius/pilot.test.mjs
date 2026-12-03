import assert from 'node:assert/strict';
import { test } from 'node:test';
import { runPilot } from './pilot.mjs';

test('SQLite pilot: real process interruption; repeatable byte-for-byte evidence', async () => {
  const first = await runPilot('sqlite', '2301');
  const repeat = await runPilot('sqlite', '2301');
  const different = await runPilot('sqlite', '2303');
  assert.deepEqual(first, repeat);
  assert.notEqual(first.evidence_sha256, different.evidence_sha256);
});

test('Postgres returns identical evidence for the same seed', {skip: !process.env.HERMES_DATABASE_URL}, async () => {
  const local = await runPilot('sqlite', '2301');
  const postgres = await runPilot('postgres', '2301');
  assert.deepEqual(local, { ...postgres, engine: 'sqlite' });
});
