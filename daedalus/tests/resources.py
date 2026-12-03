"""Measure Linux process resources with one Java core and local Node agents."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
import json
import os
from pathlib import Path
import secrets
import sqlite3
import tempfile
from threading import Event
import time
import urllib.error
import urllib.request

from smoke import AGENTS, ROOT, origin_from, process, request, wait_for


def cpu_ticks(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return int(fields[11]) + int(fields[12])


def resident_kib(pid):
    for line in Path(f"/proc/{pid}/status").read_text().splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1])
    raise RuntimeError(f"VmRSS unavailable for PID {pid}")


def observe(pids, seconds):
    frequency = os.sysconf("SC_CLK_TCK")
    start = time.monotonic()
    initial = {name: sum(map(cpu_ticks, group)) for name, group in pids.items()}
    peak = {name: sum(map(resident_kib, group)) for name, group in pids.items()}
    for tick in range(1, seconds + 1):
        time.sleep(max(0, start + tick - time.monotonic()))
        for name, group in pids.items():
            peak[name] = max(peak[name], sum(map(resident_kib, group)))
    final = {name: sum(map(cpu_ticks, group)) for name, group in pids.items()}
    elapsed = time.monotonic() - start
    return {
        name: {
            "cpu_percent_one_core": round(100 * (final[name] - initial[name]) / frequency / elapsed, 2),
            "max_sampled_rss_mib": round(peak[name] / 1024, 2),
        }
        for name in pids
    }


def run(directory, interval, seconds):
    token = secrets.token_urlsafe(32)
    log = directory / "server.log"
    env = {
        **os.environ,
        "DAEDALUS_PORT": "0",
        "DAEDALUS_OFFLINE_SECONDS": "360",
        "DAEDALUS_DB": str(directory / "genesis.sqlite"),
        "DAEDALUS_AGENT_TOKENS": json.dumps({"n4020": token}),
    }
    java = ["java", "-jar", str(ROOT / "target/daedalus-0.1.2.jar")]
    node = ["node", str(ROOT / "agent/agent.mjs")]
    with process(java, env, log) as server:
        base = wait_for(lambda: origin_from(log))
        agent_env = {
            **os.environ,
            "DAEDALUS_URL": base,
            "DAEDALUS_AGENT_ID": "n4020",
            "DAEDALUS_AGENT_TOKEN": token,
            "DAEDALUS_DISK_PATH": str(ROOT),
            "DAEDALUS_INTERVAL_MS": str(interval),
        }
        with process(node, agent_env, directory / "agent.log") as agent:
            def received_samples():
                return len(json.loads(request(base, AGENTS + "/n4020/history")[1]))

            wait_for(received_samples)
            time.sleep(5)
            before = received_samples()
            measured = observe({"java": [server.pid], "node": [agent.pid]}, seconds)
            samples = received_samples() - before
            if interval == 300_000:
                assert samples == 0
            else:
                assert samples > 0
            print(json.dumps({
                "seconds": seconds,
                "heartbeat_interval_ms": interval,
                "additional_samples": samples,
                **measured,
            }), flush=True)


def sample_times(db):
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        rows = conn.execute("SELECT agent_id, received_at FROM samples ORDER BY agent_id, received_at")
        times = {}
        for agent, at in rows:
            times.setdefault(agent, []).append(at)
        return times


def watch_sse(base, count, stop, ready):
    snapshots = []
    connections = 0
    rejected = 0
    while not stop.is_set():
        try:
            with urllib.request.urlopen(base + "/api/v1/events", timeout=6) as stream:
                assert stream.headers.get_content_type() == "text/event-stream"
                connections += 1
                for line in stream:
                    if stop.is_set():
                        break
                    if line.startswith(b"data: "):
                        snapshot = json.loads(line[6:])
                        assert len(snapshot) == count
                        assert all(row["status"] == "online" and None not in row["sample"].values()
                                   for row in snapshot)
                        snapshots.append(time.monotonic())
                        ready.set()
        except urllib.error.HTTPError as error:
            with error:
                if error.code != 503:
                    raise
                rejected += 1
        stop.wait(3)
    return snapshots, connections, rejected


def summarize_viewers(results, start, end):
    if not results:
        return {}
    intervals = []
    counts = []
    for snapshots, _, _ in results:
        arrivals = [at for at in snapshots if start <= at <= end]
        assert arrivals
        counts.append(len(arrivals))
        intervals.extend(current - previous for previous, current in zip(arrivals, arrivals[1:]))
    return {
        "sse_snapshots_per_viewer": [min(counts), max(counts)],
        "sse_max_snapshot_gap_ms": round(1000 * max(intervals)) if intervals else None,
        "sse_connections": sum(connections for _, connections, _ in results),
        "sse_http_503": sum(rejected for _, _, rejected in results),
    }


def run_fleet(directory, count, seconds, viewers=0):
    tokens = {f"load-{index:02}": secrets.token_urlsafe(32) for index in range(count)}
    log = directory / "server.log"
    db = directory / "genesis.sqlite"
    env = {
        **os.environ,
        "DAEDALUS_PORT": "0",
        "DAEDALUS_OFFLINE_SECONDS": "5",
        "DAEDALUS_DB": str(db),
        "DAEDALUS_AGENT_TOKENS": json.dumps(tokens),
    }
    java = ["java", "-jar", str(ROOT / "target/daedalus-0.1.2.jar")]
    node = ["node", str(ROOT / "agent/agent.mjs")]
    with process(java, env, log) as server, ExitStack() as children:
        base = wait_for(lambda: origin_from(log))
        agents = []
        for agent, token in tokens.items():
            agent_env = {
                **os.environ,
                "DAEDALUS_URL": base,
                "DAEDALUS_AGENT_ID": agent,
                "DAEDALUS_AGENT_TOKEN": token,
                "DAEDALUS_DISK_PATH": str(ROOT),
                "DAEDALUS_INTERVAL_MS": "2000",
            }
            agents.append(children.enter_context(process(node, agent_env, directory / (agent + ".log"))))

        def all_healthy():
            snapshot = json.loads(request(base, AGENTS)[1])
            return len(snapshot) == count and all(
                row["status"] == "online" and None not in row["sample"].values()
                for row in snapshot
            )

        wait_for(all_healthy, timeout=30)
        stop_viewers = Event()
        with ThreadPoolExecutor(max_workers=max(1, viewers)) as pool:
            ready = [Event() for _ in range(viewers)]
            subscribers = [pool.submit(watch_sse, base, count, stop_viewers, event) for event in ready]
            try:
                for event in ready:
                    assert event.wait(timeout=10), "SSE viewer did not receive the initial snapshot"
                time.sleep(5)
                before = sample_times(db)
                start = time.monotonic()
                measured = observe({"java": [server.pid], "node": [agent.pid for agent in agents]}, seconds)
                end = time.monotonic()
                after = sample_times(db)
            finally:
                stop_viewers.set()
            viewer_stats = summarize_viewers([task.result() for task in subscribers], start, end)
        assert all_healthy()
        counts = [len(after[agent]) - len(before[agent]) for agent in tokens]
        assert min(counts) > 0
        max_gap = max(
            current - previous
            for agent in tokens
            for previous, current in zip(after[agent][len(before[agent]) - 1:], after[agent][len(before[agent]):])
        )
        print(json.dumps({
            "agents": count,
            "sse_viewers": viewers,
            **viewer_stats,
            "seconds": seconds,
            "heartbeat_interval_ms": 2000,
            "additional_samples": sum(counts),
            "min_samples_per_agent": min(counts),
            "max_samples_per_agent": max(counts),
            "max_heartbeat_gap_ms": max_gap,
            **measured,
        }), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=30, choices=range(5, 120), metavar="5–119")
    parser.add_argument("--agents", type=int, nargs="+", choices=range(1, 101), metavar="1–100")
    parser.add_argument("--viewers", type=int, nargs="+", choices=range(9), metavar="0–8")
    args = parser.parse_args()
    if args.viewers and not args.agents:
        parser.error("--viewers requires --agents")
    if args.agents:
        for count in args.agents:
            for viewers in args.viewers or [0]:
                with tempfile.TemporaryDirectory() as temp:
                    run_fleet(Path(temp), count, args.seconds, viewers)
    else:
        for interval in (300_000, 2000):
            with tempfile.TemporaryDirectory() as temp:
                run(Path(temp), interval, args.seconds)
