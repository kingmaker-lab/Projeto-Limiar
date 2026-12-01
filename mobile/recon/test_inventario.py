import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class InventarioTest(unittest.TestCase):
    def cli(self, *options):
        return subprocess.run([sys.executable, "inventario.py", *options],
                              cwd=HERE, capture_output=True, text=True)

    def test_import_httpx(self):
        result = self.cli("importar", "httpx", "exemplos/httpx.inventario.jsonl")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["origins"], [
            "https://api.example.com:8443", "https://app.example.com",
        ])
        self.assertNotIn("FICTICIO", result.stdout)

    def test_import_hosts_and_reject_invalid_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "hosts.jsonl"
            path.write_text('{"host":"APP.example.com."}\n{"host":"app.example.com"}\n')
            for source in ("subfinder", "dnsx"):
                result = self.cli("importar", source, str(path))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["hosts"], ["app.example.com"])
            path.write_text('{"host":"stray.example.com:443"}\n')
            result = self.cli("importar", "dnsx", str(path))
            self.assertEqual(result.returncode, 2)
            self.assertIn("linha 1", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_archive_inventory(self):
        result = self.cli("rotas", "exemplos/urls-historicas.txt", "--scope", "escopo.exemplo.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "schema": 1,
            "unmatched_input_lines": 1,
            "routes": [
                {"origin": "https://api.example.com:8443", "path": "/docs", "parameters": []},
                {"origin": "https://app.example.com", "path": "/ajuda",
                 "parameters": ["idioma", "modo", "tema"]},
            ],
        })
        for value in ("FICTICIO", "escuro", "cdn.example.com", "#topo"):
            self.assertNotIn(value, result.stdout)


if __name__ == "__main__":
    unittest.main()
