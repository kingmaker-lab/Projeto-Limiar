"""Inspect host AVD prerequisites without provisioning or starting anything."""
import json
import os
import platform
import shutil
import stat
import sys

TOOLS = ("adb", "emulator", "sdkmanager", "avdmanager")


def kvm_status(system, probe=os.stat, access=os.access):
    if system != "Linux":
        return "not-applicable"
    path = "/dev/kvm"
    try:
        mode = probe(path).st_mode
    except FileNotFoundError:
        return "absent"
    except OSError:
        return "unobservable"
    if not stat.S_ISCHR(mode):
        return "not-character-device"
    if not access(path, os.R_OK | os.W_OK):
        return "not-readable-writable"
    return "metadata-access-ok"


def report(system, lookup=shutil.which, probe=os.stat, access=os.access):
    return {
        "schema": 1,
        "host": "linux" if system == "Linux" else "other",
        "kvm": kvm_status(system, probe, access),
        "tools_on_path": {name: bool(lookup(name)) for name in TOOLS},
    }


def main():
    args = sys.argv[1:]
    if args == ["--help"]:
        print("Uso: python3 main.py [--json]")
        return 0
    if args == ["--version"]:
        print("avd-preflight 0.1.0")
        return 0
    if args not in ([], ["--json"]):
        print("avd-preflight: argumento invalido", file=sys.stderr)
        return 1
    print(json.dumps(report(platform.system()), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
