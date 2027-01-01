"""Hélios EXP-002. One Linux process per trial, one consumer at a time."""
import collections
import json
import multiprocessing as mp
import os
from pathlib import Path
import resource
import select
import sqlite3
import sys
import tempfile
import time

SEC = 1_000_000_000
MS = SEC // 1000
STEP = 10 * MS
GAP = 250 * MS
TARGET = 61
clock = time.monotonic_ns


def item(i):
    return i, f'pedido-{i:04d}'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sizes(path):
    out = {}
    for part in ('', '-wal', '-shm'):
        file = Path(str(path) + part)
        out[part[1:] or 'db'] = file.stat().st_size if file.exists() else 0
    return out


def consume(path, pipe, fail):
    db = sqlite3.connect(path)
    db.execute('PRAGMA synchronous=FULL')
    check(db.execute('PRAGMA journal_mode').fetchone()[0] == 'wal', 'WAL')
    pipe.send(('ready',))
    while (event := pipe.recv()) is not None:
        with db:
            written = db.execute('INSERT OR IGNORE INTO effects VALUES (?,?)', event).rowcount
        if fail and event[0] == TARGET:
            # Instrumentation only. No receipt and no dequeue by the producer.
            pipe.send(('cut', clock(), event[0], written))
            os._exit(71)
        pipe.send(('ack', event[0], written))
    pipe.send(('size', sizes(path)))
    db.close()


def launch(path, crash):
    ctx = mp.get_context('spawn')
    channel, other = ctx.Pipe()
    proc = ctx.Process(target=consume, args=(path, other, crash), daemon=True)
    proc.start()
    other.close()
    return channel, proc


def run(path, seconds, cap, fail, protect):
    n = seconds * 100
    nr = seconds * 1000
    check(cap in (0, 150, 200) and seconds >= 2, 'invalid treatment')
    spacing = (SEC + cap - 1) // cap if cap else 0
    db = sqlite3.connect(path)
    check(db.execute('PRAGMA journal_mode=WAL').fetchone()[0] == 'wal', 'journal')
    db.execute('CREATE TABLE effects(id INTEGER%s, body TEXT)' %
               (' UNIQUE' if protect else ''))
    db.close()
    catalog = sqlite3.connect(':memory:')
    catalog.execute('CREATE TABLE prices(id INTEGER PRIMARY KEY, price INTEGER)')
    catalog.executemany('INSERT INTO prices VALUES (?,?)', [(k, k*3) for k in range(100)])
    catalog.commit()
    pipe, proc = launch(path, fail)
    check(pipe.poll(5) and pipe.recv() == ('ready',), 'initial startup')
    pending = collections.deque()
    arrivals, lat, dispatch, receipts = [], [], [], []
    read_trace = []
    busy = False
    state = 'up'
    cut = restart = ready = empty = q_ready = q_restart = None
    cut_written = exitcode = None
    next_send = 0
    origin = clock()
    deadline = (seconds + 9)*SEC
    while len(lat) < nr or len(receipts) < n:
        now = clock()-origin
        if now > deadline:
            raise TimeoutError((state, len(pending), len(receipts), len(lat)))
        if len(arrivals) < n and len(arrivals)*STEP <= now:
            arrivals.append(now)
            pending.append(len(arrivals))
        if len(lat) < nr and len(lat)*MS <= now:
            i = len(lat)
            k = i % 100
            scheduled = i * MS
            started = clock() - origin
            price = catalog.execute('SELECT price FROM prices WHERE id=?', (k,)).fetchone()[0]
            check(price == 3*k, 'catalog price')
            completed = clock() - origin
            lat.append(completed - scheduled)
            read_trace.append([i, scheduled, started, completed, 'completed'])
        if state == 'down':
            if now >= cut + GAP:
                proc.join(0)
                exitcode = proc.exitcode
                check(exitcode == 71, 'fault exit')
                q_restart = len(pending)
                restart = clock()-origin
                pipe, proc = launch(path, False)
                state = 'boot'
        elif pipe.poll():
            msg = pipe.recv()
            stamp = clock()-origin
            if state == 'boot':
                check(msg == ('ready',), 'startup')
                ready, q_ready, state = stamp, len(pending), 'up'
            elif msg[0] == 'cut':
                check(fail and cut is None and busy and msg[2] == pending[0] == TARGET,
                      'unexpected interruption')
                cut, cut_written = msg[1]-origin, msg[3]
                state, busy = 'down', False
                pipe.close()
            else:
                check(busy and msg[0] == 'ack' and pending[0] == msg[1], 'FIFO')
                pending.popleft()
                receipts.append([stamp, msg[1], msg[2]])
                busy = False
                if (ready is not None and empty is None and not pending
                        and (len(arrivals) == n or stamp < len(arrivals)*STEP)):
                    empty = stamp
                    next_send = 0
        if state == 'up' and pending and not busy:
            stamp = clock()-origin
            if stamp >= next_send:
                dispatch.append([stamp, pending[0]])
                pipe.send(item(pending[0]))
                busy = True
                if ready is not None and empty is None:
                    next_send = stamp + spacing
        if len(lat) == nr and len(receipts) == n:
            break
        wake = min(len(arrivals)*STEP if len(arrivals)<n else deadline,
                   len(lat)*MS if len(lat)<nr else deadline)
        if state == 'down':
            wake = min(wake, cut+GAP)
        elif state == 'up' and pending and not busy:
            wake = min(wake, next_send)
        delay = (origin + wake - clock()) / SEC
        if delay > 0:
            select.select([] if state == 'down' else [pipe], [], [], delay)

    pipe.send(None)
    tag, footprint = pipe.recv()
    proc.join(5)
    check(tag == 'size' and proc.exitcode == 0, 'shutdown')
    child = resource.getrusage(resource.RUSAGE_CHILDREN)
    own = resource.getrusage(resource.RUSAGE_SELF)
    db = sqlite3.connect(path)
    counts = collections.Counter(db.execute('SELECT id,body FROM effects'))
    db.close()
    expected = {item(i) for i in range(1,n+1)}
    return dict(arrival_ns=arrivals, read_latency_ns=lat, read_trace=read_trace, sent=dispatch, ack=receipts,
                cut_ns=cut, cut_writes=cut_written, exitcode=exitcode, restart_ns=restart,
                ready_ns=ready, empty_ns=empty, q_restart=q_restart, q_ready=q_ready,
                missing=sorted(expected-counts.keys()), unexpected=sorted(counts.keys()-expected),
                extra=[i for (i,_),k in counts.items() for _ in range(k-1)],
                effects=sum(counts.values()), file_bytes=footprint,
                final_db_bytes=path.stat().st_size,
                cpu_ms=[round((r.ru_utime+r.ru_stime)*1000,4) for r in (own,child)],
                rss_kib=[r.ru_maxrss for r in (own,child)])


if __name__ == '__main__':
    # run.py owns the hardware checks and supplies an isolated directory.
    directory, seconds, cap, fault, protected = sys.argv[1:]
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        row = run(Path(tmp)/'effects.db', int(seconds), int(cap),
                  bool(int(fault)), bool(int(protected)))
        print(json.dumps(row, separators=(',',':')))
