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

function cpuPercent(previous, current) {
  if (!previous || !current) return null;
  const ticks = current.total - previous.total;
  const idle = current.idle - previous.idle;
  return ticks > 0 && idle >= 0 && idle <= ticks ? 100 * (ticks - idle) / ticks : null;
}

function readCpu() {
  try {
    return cpuCounters();
  } catch {
    return null;
  }
}

function readRam() {
  try {
    const total = os.totalmem();
    const used = total - os.freemem();
    if (Number.isSafeInteger(total) && total > 0 && used >= 0 && used <= total) {
      return { ramUsed: used, ramTotal: total };
    }
  } catch {
    // Keep the heartbeat available if the OS cannot provide counters.
  }
  return { ramUsed: null, ramTotal: null };
}

let diskProbe;

async function readDisk() {
  // Keep at most one operation in flight if a filesystem stalls.
  let disk = null;
  if (!diskProbe) {
    diskProbe = statfs(diskPath, { bigint: true }).catch(() => null).finally(() => {
      diskProbe = undefined;
    });
    disk = await Promise.race([diskProbe, sleep(750, null, { ref: false })]);
  }
  if (disk) {
    const total = Number(disk.blocks * disk.bsize);
    const used = Number((disk.blocks - disk.bfree) * disk.bsize);
    if (Number.isSafeInteger(total) && total > 0 && used >= 0 && used <= total) {
      return { diskUsed: used, diskTotal: total };
    }
  }
  return { diskUsed: null, diskTotal: null };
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
  let previous = readCpu();
  await sleep(1000, undefined, { signal: stop.signal });
  while (!stop.signal.aborted) {
    const current = readCpu();
    try {
      if (!registered) {
        const status = await post(base, 'register', {});
        if (status !== 200 && status !== 201) throw new Error('Registro HTTP ' + status);
        registered = true;
        console.log('Agente registrado');
      }
      const value = {
        cpuPercent: cpuPercent(previous, current),
        ...readRam(),
        ...await readDisk(),
      };
      const status = await post(base, 'heartbeat', value);
      if (status === 404) registered = false;
      if (status !== 204) throw new Error('Heartbeat HTTP ' + status);
    } catch (error) {
      if (!stop.signal.aborted) console.error('Envio do heartbeat falhou:', error.message);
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
