"""Reject executable binary formats in tracked files regardless of extension."""
import os
import subprocess
from pathlib import Path

magics = (b"\x7fELF", b"MZ", b"\xca\xfe\xba\xbe", b"\x00asm",
          b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf")
bad = []
for entry in subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0"):
    if entry:
        path = Path(os.fsdecode(entry))
        with path.open("rb") as source:
            if source.read(4).startswith(magics):
                bad.append(str(path))
if bad:
    raise SystemExit("Executáveis no índice Git: " + ", ".join(bad))
