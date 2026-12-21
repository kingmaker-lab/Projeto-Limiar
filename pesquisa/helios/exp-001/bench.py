"""Linux, Python 3. Medidas em segundos, exceto onde indicado."""
import collections, json, multiprocessing as mp, os, resource, select, sqlite3
import subprocess, sys, tempfile, time
from pathlib import Path

clock = time.monotonic
N, READS, TARGET = 200, 2000, 61
STEP, GAP = .010, .250

def event(i):
    return i, f'pedido-{i:04d}'

def consume(path, channel, crash):
    db = sqlite3.connect(path)
    db.execute('pragma synchronous=FULL')
    channel.send('ready')
    while (item := channel.recv()) is not None:
        with db:
            db.execute('insert or ignore into effects values (?,?)', item)
        if crash and item[0] == TARGET:
            channel.send(('commit', clock()))
            os._exit(71)
        channel.send(item[0])
    db.close()

def run(path, protected, fault):
    db = sqlite3.connect(path)
    assert db.execute('pragma journal_mode=WAL').fetchone()[0] == 'wal'
    db.execute('create table effects(id integer %s, body text)' %
               ('unique' if protected else ''))
    db.close()
    catalog = sqlite3.connect(':memory:')
    catalog.execute('create table prices(id integer primary key, price integer)')
    catalog.executemany('insert into prices values (?,?)', [(i,i*3) for i in range(100)])
    catalog.commit()
    ctx = mp.get_context('spawn')
    def launch(crash):
        pipe, other = ctx.Pipe()
        child = ctx.Process(target=consume,args=(path,other,crash),daemon=True)
        child.start()
        other.close()
        return pipe, child

    pipe, child = launch(fault)
    assert pipe.poll(5) and pipe.recv() == 'ready'
    start = clock()
    reads, acks, arrivals = [], [], []
    pending = collections.deque()
    busy = False
    state = 'up'
    cut = restart = ready = empty = backlog = None
    while len(reads)<READS or len(acks)<N:
        now = clock()-start
        if now > 10:
            raise TimeoutError(state)
        if len(arrivals)<N and now >= len(arrivals)*STEP:
            arrivals.append(now)
            pending.append(len(arrivals))
        if len(reads)<READS and now >= len(reads)*.001:
            k = len(reads)%100
            value = catalog.execute('select price from prices where id=?',(k,)).fetchone()[0]
            assert value == 3*k
            reads.append(clock()-start)
        if state == 'down' and now >= cut+GAP:
            assert child.exitcode == 71
            restart, backlog = now, len(pending)
            pipe, child = launch(False)
            state = 'boot'
        if state in ('boot','up') and pipe.poll():
            msg = pipe.recv()
            if state == 'boot':
                assert msg == 'ready'
                ready = clock()-start
                state = 'up'
            elif isinstance(msg,tuple):
                assert fault and pending[0]==TARGET and cut is None and msg[0]=='commit'
                cut = msg[1]-start
                state = 'down'
                busy = False
                pipe.close()
            else:
                assert msg == pending.popleft()
                busy = False
                acks.append(clock()-start)
                if ready is not None and empty is None and not pending and (
                        len(arrivals)==N or acks[-1]<len(arrivals)*STEP):
                    empty = acks[-1]
        if state == 'down':
            child.join(0)
            if child.exitcode is not None:
                assert child.exitcode == 71
        if state == 'up' and pending and not busy:
            pipe.send(event(pending[0]))
            busy = True
        if len(reads)==READS and len(acks)==N:
            break
        deadline = min(len(reads)*.001 if len(reads)<READS else 10,
                       len(arrivals)*STEP if len(arrivals)<N else 10)
        delay = max(0, start+deadline-clock())
        if state == 'down':
            time.sleep(delay)
        elif delay:
            select.select([pipe],[],[],delay)
    pipe.send(None)
    child.join(5)
    assert child.exitcode == 0 and fault == (empty is not None)
    cpu = time.process_time()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    db = sqlite3.connect(path)
    counts = collections.Counter(db.execute('select * from effects'))
    expected = {event(i) for i in range(1,N+1)}
    return dict(protected=protected,fault=fault,cut=cut,restart=restart,ready=ready,
                empty=empty,backlog=backlog,reads=reads,arrivals=arrivals,acks=acks,
                missing=sorted(expected-counts.keys()),unexpected=sorted(counts.keys()-expected),
                extra=[i for (i,_),n in counts.items() for _ in range(n-1)],
                cpu_ms=1000*(cpu+usage.ru_utime+usage.ru_stime),
                producer_kib=rss,consumer_kib=usage.ru_maxrss)

if __name__=='__main__':
    if sys.argv[1]=='one':
        with tempfile.TemporaryDirectory(dir='.') as temp:
            print(json.dumps(run(str(Path(temp)/'effects.db'),*map(lambda s:s=='1',sys.argv[2:]))))
    else:
        cases=['00','01','10','11']
        with open(sys.argv[1],'x') as out:
            for block,order in enumerate(['0132','1203','2310','3021'],1):
                for index in order:
                    case=cases[int(index)]
                    row=json.loads(subprocess.check_output([sys.executable,__file__,'one',*case]))
                    print(json.dumps(dict(block=block,**row)),file=out,flush=True)
                    print(block,case,row['extra'],row['empty'],flush=True)
