import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { setTimeout as delay } from 'node:timers/promises';
import { runPilot } from './pilot.mjs';

let report = { status: 'running', experiment: 'HERMES-EXP-001' };
const server = createServer((req, res) => {
  res.setHeader('cache-control', 'no-store');
  res.setHeader('x-content-type-options', 'nosniff');
  res.setHeader('x-robots-tag', 'noindex, nofollow');
  if (!['HEAD', 'GET'].includes(req.method)) {
    res.writeHead(405, { allow: 'GET, HEAD' }).end();
    return;
  }
  if (req.url === '/healthz') {
    res.writeHead(200).end();
    return;
  }
  if (req.url !== '/' && req.url !== '/report.json') {
    res.writeHead(404).end();
    return;
  }
  res.writeHead(report.status === 'passed' ? 200 : 503, { 'content-type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(report, null, 2) + '\n');
});
server.listen(Number(process.env.PORT ?? 10000), '0.0.0.0');

const transient = new Set(['ECONNREFUSED', 'ECONNRESET', 'ENOTFOUND', 'EAI_AGAIN', '57P03', 'ETIMEDOUT']);
try {
  const seed = '2301';
  const local = await runPilot('sqlite', seed);
  let remote;
  for (let tries = 1; ; tries++) {
    try {
      remote = await runPilot('postgres', seed);
      break;
    } catch (error) {
      if (tries === 8 || !transient.has(error.code)) throw error;
      await delay(3000);
    }
  }
  assert.deepEqual(local, { ...remote, engine: 'sqlite' });
  report = {
    status: 'passed', experiment: 'HERMES-EXP-001', engines: ['sqlite', 'postgres'], seed,
    scenarios: remote.scenarios, persistedResults: remote.final.results.length,
    auditEvents: remote.final.audit.length, evidence_sha256: remote.evidence_sha256,
    revision: /^[0-9a-f]{40}$/.test(process.env.RENDER_GIT_COMMIT ?? '') ? process.env.RENDER_GIT_COMMIT : null,
  };
  console.log(JSON.stringify(report));
} catch (error) {
  report = { status: 'failed', experiment: 'HERMES-EXP-001' };
  console.error('Mercurius report failed:', error.code ?? error.name);
}
