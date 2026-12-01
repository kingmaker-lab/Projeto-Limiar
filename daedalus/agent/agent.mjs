import os from 'node:os';
import { statfs } from 'node:fs/promises';
import { setTimeout as sleep } from 'node:timers/promises';

const id = process.env.DAEDALUS_AGENT_ID;
const token = process.env.DAEDALUS_AGENT_TOKEN;
const interval = Number(process.env.DAEDALUS_INTERVAL_MS ?? 10_000);
const diskPath = process.env.DAEDALUS_DISK_PATH ?? process.cwd();
const stop = new AbortController();
process.once('SIGTERM', () => stop.abort());
process.once('SIGINT', () => stop.abort());

function endpoint() {
  const url = new URL(process.env.DAEDALUS_URL ?? 'http://127.0.0.1:8080');
  if (url.username || url.password || url.pathname !== '/' || url.search || url.hash) {
    throw new Error('DAEDALUS_URL deve conter apenas a origem do servidor');
  }
  if (url.protocol !== 'https:' &&
      !(url.protocol === 'http:' && url.hostname === '127.0.0.1')) {
    throw new Error('Use HTTPS ou HTTP em 127.0.0.1');
  }
  return url.origin + '/api/v1/agents/' + id;
}

function cpuCounters() {
  const cores = os.cpus();
  return cores.reduce(({ idle, total }, { times }) => ({
    idle: idle + times.idle,
    total: total + times.user + times.nice + times.sys + times.idle + times.irq,
  }), { idle: 0, total: 0 });
}

async function sample(previous, current) {
  const ticks = current.total - previous.total;
  const idle = current.idle - previous.idle;
  if (ticks <= 0 || idle < 0 || idle > ticks) throw new Error('Contadores de CPU indisponíveis');
  const disk = await statfs(diskPath, { bigint: true });
  const ramTotal = os.totalmem();
  const diskTotal = Number(disk.blocks * disk.bsize);
  const diskUsed = Number((disk.blocks - disk.bfree) * disk.bsize);
  if (!Number.isSafeInteger(diskTotal) || diskTotal <= 0 || diskUsed < 0 || diskUsed > diskTotal) {
    throw new Error('Contadores de disco indisponíveis');
  }
  return {
    cpuPercent: 100 * (ticks - idle) / ticks,
    ramUsed: ramTotal - os.freemem(),
    ramTotal,
    diskUsed,
    diskTotal,
  };
}

async function post(base, action, value) {
  const response = await fetch(base + '/' + action, {
    method: 'POST',
    redirect: 'error',
    headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
    signal: AbortSignal.any([stop.signal, AbortSignal.timeout(5000)]),
    body: JSON.stringify(value),
  });
  await response.body?.cancel();
  return response.status;
}

async function run() {
  if (!/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/.test(id ?? '') ||
      !/^[A-Za-z0-9_-]{32,128}$/.test(token ?? '') ||
      !Number.isInteger(interval) || interval < 2000 || interval > 300_000) {
    throw new Error('Confira ID, token e intervalo de 2000 a 300000 ms');
  }

  const base = endpoint();
  let registered = false;
  let previous = cpuCounters();
  await sleep(1000, undefined, { signal: stop.signal });
  while (!stop.signal.aborted) {
    const current = cpuCounters();
    try {
      if (!registered) {
        const status = await post(base, 'register', {});
        if (status !== 200 && status !== 201) throw new Error('Registro HTTP ' + status);
        registered = true;
        console.log('Agente registrado');
      }
      const value = await sample(previous, current);
      const status = await post(base, 'heartbeat', value);
      if (status === 404) registered = false;
      if (status !== 204) throw new Error('Heartbeat HTTP ' + status);
    } catch (error) {
      if (!stop.signal.aborted) console.error('Coleta ou envio falhou:', error.message);
    }
    previous = current;
    await sleep(interval, undefined, { signal: stop.signal });
  }
}

try {
  await run();
} catch (error) {
  if (!stop.signal.aborted) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
