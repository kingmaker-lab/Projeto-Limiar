"""Offline tests using synthetic layouts and an untouched Linux CLI smoke."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import preflight


class PreflightTests(unittest.TestCase):
    root = preflight.TERMUX_PREFIXES[0]
    python_path = str(root / "bin/python3")

    def inspect(self, runtime=False, marker=True, executable=None, tools=None,
                aliases=None, local_tools=None):
        if executable is None:
            executable = self.python_path
        if tools is None:
            tools = {name: str(self.root / "bin" / name) for name in preflight.TOOLS}
        aliases = aliases or {}
        return preflight.inspect(runtime, marker, executable, tools.get,
                                 lambda path: aliases.get(path, path),
                                 lambda name, directory: (local_tools or {}).get((name, directory)))

    def test_android_marker_accepts_termux_layout(self):
        report = self.inspect()
        self.assertEqual(report["environment"], "termux-layout-detected")
        self.assertEqual(set(report["dependencies"].values()), {"found"})

    def test_android_python_without_filesystem_marker(self):
        self.assertEqual(self.inspect(runtime=True, marker=False)["environment"],
                         "termux-layout-detected")

    def test_legacy_linux_without_android_signal_is_unconfirmed(self):
        self.assertEqual(self.inspect(marker=False)["environment"],
                         "termux-layout-android-unconfirmed")

    def test_android_with_system_or_proot_python_does_not_confirm_termux(self):
        for path in ("/system/bin/python3", "/usr/bin/python3",
                     "/data/data/com.termux/files/usr/bin-sibling/python3", ""):
            with self.subTest(path=path):
                self.assertEqual(self.inspect(executable=path)["environment"],
                                 "android-termux-unconfirmed")

    def test_layout_alias_resolves(self):
        alias = preflight.TERMUX_PREFIXES[1]
        other = alias / "bin/python3"
        self.assertEqual(self.inspect(executable=str(other), aliases={
            alias: self.root, other: self.root / "bin/python3",
        })["environment"], "termux-layout-detected")

    def test_missing_dependencies_and_symlink_escape(self):
        alias = self.root / "bin/java"
        result = self.inspect(tools={"java": str(alias)}, aliases={
            alias: Path("/usr/bin/java"),
        })["dependencies"]
        self.assertEqual(result["java"], "outside-termux-prefix")
        self.assertEqual(result["javac"], "missing")

    def test_external_path_shadows_an_in_prefix_executable(self):
        outside = "/usr/bin/java"
        inside = self.root / "bin/java"
        local = {("java", self.root / "bin"): str(inside)}
        self.assertEqual(self.inspect(tools={"java": outside},
                                      local_tools=local)["dependencies"]["java"],
                         "termux-tool-shadowed")
        self.assertEqual(self.inspect(tools={"java": outside},
                                      local_tools=local,
                                      aliases={inside: Path(outside)})["dependencies"]["java"],
                         "outside-termux-prefix")

    @unittest.skipUnless(sys.platform == "linux" and not hasattr(sys, "getandroidapilevel")
                         and not Path("/system/bin/getprop").exists(),
                         "plain Linux negative control")
    def test_cli_reports_plain_linux_without_fabricating_tool_output(self):
        script = Path(preflight.__file__).resolve()
        result = subprocess.run([sys.executable, "-I", "-B", str(script)],
                                env={**os.environ, "PATH": "/not-a-directory",
                                     "PREFIX": str(self.root)},
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "schema": 1, "environment": "non-android-or-unobserved",
            "dependencies": dict.fromkeys(preflight.TOOLS, "missing"),
        })


if __name__ == "__main__":
    unittest.main()
