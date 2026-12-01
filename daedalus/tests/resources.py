"""Measure Linux process CPU and resident memory with one local Java/Node pair."""
import argparse
import json
import os
from pathlib import Path
import secrets
import tempfile
import time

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
    initial = {name: cpu_ticks(pid) for name, pid in pids.items()}
    peak = {name: resident_kib(pid) for name, pid in pids.items()}
    for tick in range(1, seconds + 1):
        time.sleep(max(0, start + tick - time.monotonic()))
        for name, pid in pids.items():
            peak[name] = max(peak[name], resident_kib(pid))
    final = {name: cpu_ticks(pid) for name, pid in pids.items()}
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
            measured = observe({"java": server.pid, "node": agent.pid}, seconds)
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=30, choices=range(5, 120), metavar="5–119")
    args = parser.parse_args()
    for interval in (300_000, 2000):
        with tempfile.TemporaryDirectory() as temp:
            run(Path(temp), interval, args.seconds)
