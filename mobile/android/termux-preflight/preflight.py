"""Read-only offline preflight for the standard Termux AAB verification path."""
import json
import os
import shutil
import sys
from pathlib import Path

TERMUX_PREFIXES = (
    Path("/data/data/com.termux/files/usr"),
    Path("/data/user/0/com.termux/files/usr"),
)
TOOLS = ("java", "javac", "keytool", "jarsigner")


def under(path, directory):
    return directory in path.parents


def inspect(android_runtime, android_marker, executable, lookup, resolve, lookup_in_prefix):
    roots = [resolve(prefix) for prefix in TERMUX_PREFIXES]
    python_path = resolve(Path(executable)) if executable else None
    termux_root = next(
        (root for root in roots if python_path and under(python_path, root / "bin")),
        None,
    )
    if termux_root and (android_runtime or android_marker):
        environment = "termux-layout-detected"
    elif android_runtime or android_marker:
        environment = "android-termux-unconfirmed"
    elif termux_root:
        environment = "termux-layout-android-unconfirmed"
    else:
        environment = "non-android-or-unobserved"

    dependencies = {}
    for name in TOOLS:
        found = lookup(name)
        if not found:
            dependencies[name] = "missing"
        elif termux_root is not None and not under(resolve(Path(found)), termux_root):
            local = lookup_in_prefix(name, termux_root / "bin")
            dependencies[name] = (
                "termux-tool-shadowed"
                if local and under(resolve(Path(local)), termux_root)
                else "outside-termux-prefix"
            )
        else:
            dependencies[name] = "found"

    return {"schema": 1, "environment": environment, "dependencies": dependencies}


def main():
    report = inspect(
        sys.platform == "android" or callable(getattr(sys, "getandroidapilevel", None)),
        os.path.isfile("/system/bin/getprop") and os.path.isfile("/system/bin/app_process"),
        sys.executable,
        shutil.which,
        lambda path: Path(os.path.realpath(path)),
        lambda name, directory: shutil.which(name, path=str(directory)),
    )
    print(json.dumps(report, sort_keys=True))
    if report["environment"] != "termux-layout-detected":
        return 2
    return 0 if set(report["dependencies"].values()) == {"found"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
