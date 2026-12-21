"""Run the packaged Java server and real Node agent against a temporary SQLite DB."""
import contextlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
AGENT = "/api/v1/agents/test-host"
AGENTS = "/api/v1/agents"
REGISTER = AGENT + "/register"
HEARTBEAT = AGENT + "/heartbeat"
HISTORY = AGENT + "/history"


@contextlib.contextmanager
def process(command, env, log_path):
    with open(log_path, "w+") as log:
        child = subprocess.Popen(command, env=env, stdout=log, stderr=log)
        try:
            yield child
        except Exception:
            log.seek(0)
            print(log.read())
            raise
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()


def wait_for(check, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(0.1)
    raise AssertionError("Timed out waiting for " + check.__name__)


def origin_from(log):
    match = re.search(r"http://127\.0\.0\.1:[0-9]+", log.read_text())
    return match.group() if match else None


def request(base, path, *, body=None, token=None):
    headers = {}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(base + path, headers=headers, data=body)
    try:
        with urllib.request.urlopen(req, timeout=5) as result:
            return result.status, result.read()
    except urllib.error.HTTPError as error:
        with error:
            return error.code, error.read()


def event_with_status(stream, expected, matches=lambda agent: True):
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        line = stream.readline()
        if not line:
            break
        if line.startswith(b"data: "):
            snapshot = json.loads(line[6:])
            if snapshot and snapshot[0]["status"] == expected and matches(snapshot[0]):
                return snapshot[0]
    raise AssertionError("Expected SSE state " + expected)


def run(directory):
    db = directory / "genesis.sqlite"
    log = directory / "server.log"
    token = secrets.token_urlsafe(32)
    other = secrets.token_urlsafe(32)
    server_env = {
        **os.environ,
        "DAEDALUS_PORT": "0",
        "DAEDALUS_OFFLINE_SECONDS": "5",
        "DAEDALUS_DB": str(db),
        "DAEDALUS_AGENT_TOKENS": json.dumps({"test-host": token, "other-host": other}),
    }
    java = ["java", "-jar", str(ROOT / "target/daedalus-0.1.2.jar")]
    with process(java, server_env, log):
        base = wait_for(lambda: origin_from(log))
        assert json.loads(request(base, "/health")[1])["status"] == "ok"
        assert b'type="module"' in request(base, "/")[1]
        assert b"EventSource" in request(base, "/app.js")[1]
        assert request(base, HISTORY)[0] == 404
        assert request(base, REGISTER, body=b"{}")[0] == 401
        assert request(base, REGISTER, body=b"{}", token=other)[0] == 401
        assert request(base, REGISTER, body=b" " * 1025, token=token)[0] == 413
        assert request(base, REGISTER, body=b"{}{}", token=token)[0] == 400
        assert request(base, REGISTER, body=b"{}", token=token)[0] == 201
        assert request(base, REGISTER, body=b"{}", token=token)[0] == 200
        assert request(base, HISTORY) == (200, b"[]")
        assert request(base, HEARTBEAT, body=b'{"cpuPercent":120}', token=token)[0] == 400

        invalid_pair = b'{"cpuPercent":null,"ramUsed":null,"ramTotal":null,"diskUsed":7,"diskTotal":null}'
        assert request(base, HEARTBEAT, body=invalid_pair, token=token)[0] == 400
        disk = directory / "disk"
        disk.mkdir()

        with urllib.request.urlopen(base + "/api/v1/events", timeout=12) as stream:
            assert stream.headers.get_content_type() == "text/event-stream"
            event_with_status(stream, "pending")
            agent_env = {
                **os.environ,
                "DAEDALUS_URL": base,
                "DAEDALUS_AGENT_ID": "test-host",
                "DAEDALUS_AGENT_TOKEN": token,
                "DAEDALUS_DISK_PATH": str(disk),
                "DAEDALUS_INTERVAL_MS": "2000",
            }
            with process(["node", str(ROOT / "agent/agent.mjs")], agent_env, directory / "agent.log"):
                first = event_with_status(stream, "online")
                second = event_with_status(stream, "online")
                assert second["lastSeen"] > first["lastSeen"]
                history = json.loads(request(base, HISTORY)[1])
                assert history == sorted(history, key=lambda row: row["receivedAt"], reverse=True)
                for update in (first, second):
                    assert {"receivedAt": update["lastSeen"], **update["sample"]} in history
                sample = second["sample"]
                assert 0 <= sample["cpuPercent"] <= 100
                for metric in ("ram", "disk"):
                    assert 0 <= sample[metric + "Used"] <= sample[metric + "Total"]
                    assert sample[metric + "Total"] > 0
                print("Amostra observada:", json.dumps(sample), flush=True)

                disk.rmdir()
                degraded = event_with_status(stream, "online", lambda row: row["sample"]["diskUsed"] is None)
                disk_at = degraded["lastValidAt"]["disk"]
                assert second["lastSeen"] <= disk_at < degraded["lastSeen"]
                still_online = event_with_status(
                    stream, "online", lambda row: row["lastSeen"] >= degraded["lastSeen"] + 5000
                )
                assert still_online["sample"]["diskTotal"] is None
                assert still_online["sample"]["cpuPercent"] is not None
                assert still_online["sample"]["ramTotal"] > 0
                assert still_online["lastValidAt"] == {
                    "disk": disk_at, "cpu": still_online["lastSeen"], "ram": still_online["lastSeen"]
                }
                history = json.loads(request(base, HISTORY)[1])
                assert {"receivedAt": still_online["lastSeen"], **still_online["sample"]} in history

                disk.mkdir()
                recovered = event_with_status(stream, "online", lambda row: row["sample"]["diskUsed"] is not None)
                assert recovered["lastValidAt"]["disk"] == recovered["lastSeen"] > still_online["lastSeen"]
                print("Coleta de disco falhou e voltou no mesmo processo Node.js.", flush=True)
            offline = event_with_status(stream, "offline")
            assert offline == json.loads(request(base, AGENTS)[1])[0]

        records = json.loads(request(base, "/api/v1/audit")[1])
        assert len(records) == 1
        assert records[0]["agentId"] == "test-host" and records[0]["action"] == "registered"

    with contextlib.closing(sqlite3.connect(db)) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone() == ("ok",)

    with process(java, server_env, log):
        base = wait_for(lambda: origin_from(log))
        assert json.loads(request(base, AGENTS)[1]) == [offline]
        assert json.loads(request(base, "/api/v1/audit")[1]) == records
        persisted = json.loads(request(base, HISTORY)[1])
        assert len(persisted) >= 2
        assert persisted[0] == {"receivedAt": offline["lastSeen"], **offline["sample"]}

    # Recreate the 0.1.0 schema and verify that the existing last sample is recovered.
    with contextlib.closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("DROP TRIGGER record_sample")
        conn.execute("DROP TABLE samples")
        for column in ("cpu_at", "ram_at", "disk_at"):
            conn.execute(f"ALTER TABLE agents DROP COLUMN {column}")
        conn.execute("PRAGMA user_version = 0")
    with process(java, server_env, log):
        base = wait_for(lambda: origin_from(log))
        assert json.loads(request(base, HISTORY)[1]) == persisted[:1]
        assert json.loads(request(base, AGENTS)[1]) == [offline]
        assert json.loads(request(base, "/api/v1/audit")[1]) == records

    # Exercise the same retention trigger without waiting two minutes for 121 heartbeats.
    with contextlib.closing(sqlite3.connect(db)) as conn, conn:
        timestamps = range(offline["lastSeen"] + 1000, offline["lastSeen"] + 122000, 1000)
        conn.executemany("UPDATE agents SET last_seen = ?", ((at,) for at in timestamps))
        count, oldest, newest = conn.execute(
            "SELECT COUNT(*), MIN(received_at), MAX(received_at) FROM samples"
        ).fetchone()
        assert (count, oldest, newest) == (120, timestamps[1], timestamps[-1])

    print("OK: autenticação, limites, SSE, coleta degradada, recuperação, offline, auditoria, migração e retenção")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        run(Path(temp))
