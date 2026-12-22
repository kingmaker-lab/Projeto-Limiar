import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from types import SimpleNamespace
import unittest

from main import TOOLS, kvm_status, report


def unavailable(error):
    def probe(_path):
        raise error
    return probe


def metadata(mode):
    return lambda _path: SimpleNamespace(st_mode=mode)


class AvdTests(unittest.TestCase):
    def test_missing_and_unobservable(self):
        self.assertEqual(kvm_status("Linux", unavailable(FileNotFoundError())),
                         "absent")
        self.assertEqual(kvm_status("Linux", unavailable(PermissionError())),
                         "unobservable")

    def test_regular_file_is_not_kvm(self):
        self.assertEqual(kvm_status("Linux", metadata(stat.S_IFREG)),
                         "not-character-device")

    def test_character_node_requires_read_and_write(self):
        calls = []

        def allow(path, mode):
            calls.append((path, mode))
            return True

        self.assertEqual(kvm_status("Linux", metadata(stat.S_IFCHR), allow),
                         "metadata-access-ok")
        self.assertEqual(calls, [("/dev/kvm", os.R_OK | os.W_OK)])
        self.assertEqual(kvm_status("Linux", metadata(stat.S_IFCHR), lambda *_: False),
                         "not-readable-writable")

    def test_non_linux_does_not_probe_kvm(self):
        self.assertEqual(kvm_status("Darwin", unavailable(AssertionError())),
                         "not-applicable")

    def test_report_hides_discovered_paths(self):
        result = report("Linux", lambda t: "/private/sdk/adb" if t == "adb" else None,
                        unavailable(FileNotFoundError()))
        self.assertEqual(result["tools_on_path"], {t: t == "adb" for t in TOOLS})
        self.assertNotIn("/private", json.dumps(result))

    def test_cli_with_empty_path(self):
        path = Path(__file__).with_name("main.py").resolve()
        result = subprocess.run([sys.executable, "-I", "-B", str(path)],
                                env={**os.environ, "PATH": ""},
                                capture_output=True, text=True, timeout=10, check=True)
        data = json.loads(result.stdout)
        self.assertEqual(data["schema"], 1)
        self.assertEqual(data["tools_on_path"], dict.fromkeys(TOOLS, False))
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
