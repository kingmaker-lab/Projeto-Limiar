"""CERBERUS Fase II: consistent SQLite snapshots and signed recovery checkpoints.

Offline experiment. A checkpoint in a separate directory detects rollback of the
live database IF the attacker cannot also alter the checkpoint or operator key.
This is not a substitute for external write-once storage or independent identity.
"""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from datetime import datetime, timezone

from . import core
from .__main__ import read_key


SNAPSHOT_FILE = "snapshot.sqlite"
MANIFEST_FILE = "manifest.json"
DOMAIN = b"snapshot-v1"


def _hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_hash(value):
    return (type(value) is str and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def _check_key(key):
    if type(key) is not bytes or len(key) != 32:
        raise core.Rejected("a chave de autenticação precisa ter 32 bytes")


def _sync_file(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _open_readonly(path):
    return sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2,
        isolation_level=None,
    )


def _scan_history(path, key, *, requested_generation=None):
    """Inspect a stable SQLite read snapshot and verify every revision MAC."""
    _check_key(key)
    if not path.is_file():
        raise core.Rejected("banco indisponível")
    db = _open_readonly(path)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        integrity = db.execute("PRAGMA integrity_check").fetchone()
        if integrity != ("ok",):
            raise core.Rejected("integridade estrutural do SQLite inválida")
        rows = db.execute(
            "SELECT generation, policy, action, source, mac "
            "FROM revisions ORDER BY generation ASC"
        )
        last_generation = -1
        last_mac = None
        anchor_mac = None
        for generation, payload, action, source, mac in rows:
            if type(generation) is not int or generation != last_generation + 1:
                raise core.Rejected("histórico descontínuo")
            if action not in ("init", "apply", "restore"):
                raise core.Rejected("ação de revisão inválida")
            if (generation == 0 and (action != "init" or source is not None)) or (
                generation > 0 and (
                    action == "init"
                    or (action != "restore" and source is not None)
                    or (action == "restore" and (
                        type(source) is not int or not 0 <= source < generation
                    ))
                )
            ):
                raise core.Rejected("linhagem de revisão inválida")
            policy = json.loads(payload)
            core.validate_policy(policy)
            state = {
                "generation": generation, "policy": policy,
                "action": action, "source": source,
            }
            if not _is_hash(mac) or not hmac.compare_digest(
                core.sign(key, b"revision-v1", state), mac
            ):
                raise core.Rejected("integridade de revisão inválida")
            if generation == requested_generation:
                anchor_mac = mac
            last_generation = generation
            last_mac = mac
        if last_generation < 0:
            raise core.Rejected("histórico vazio")
        return {
            "generation": last_generation,
            "revision_mac": last_mac,
            "anchor_revision_mac": anchor_mac,
        }
    finally:
        db.rollback()
        db.close()


def _read_manifest(directory, key):
    _check_key(key)
    with (directory / MANIFEST_FILE).open("rb") as stream:
        manifest = core.read_json(stream)
    expected = {
        "format", "generation", "revision_mac", "snapshot_sha256",
        "created_utc", "mac",
    }
    if type(manifest) is not dict or manifest.keys() != expected:
        raise core.Rejected("manifesto de snapshot inválido")
    if (type(manifest["format"]) is not int or manifest["format"] != 1
            or type(manifest["generation"]) is not int
            or not 0 <= manifest["generation"] <= core.MAX_GENERATION
            or not _is_hash(manifest["revision_mac"])
            or not _is_hash(manifest["snapshot_sha256"])
            or type(manifest["created_utc"]) is not str
            or len(manifest["created_utc"]) > 64
            or not _is_hash(manifest["mac"])):
        raise core.Rejected("campos do manifesto inválidos")
    unsigned = {k: v for k, v in manifest.items() if k != "mac"}
    if not hmac.compare_digest(core.sign(key, DOMAIN, unsigned), manifest["mac"]):
        raise core.Rejected("autenticação de snapshot recusada")
    return manifest


def create_snapshot(database, key, destination):
    """Create an independently stored, authenticated, consistent backup directory.

    Never intentionally replaces an existing directory. The manifest is written
    last and a failed/incomplete package must not pass verification.
    """
    _check_key(key)
    database = Path(database)
    destination = Path(destination)
    if os.path.lexists(destination):
        raise core.Rejected("destino de snapshot já existe")
    parent = destination.parent
    if not parent.is_dir():
        raise core.Rejected("diretório de destino indisponível")
    with tempfile.TemporaryDirectory(dir=parent, prefix=".cerberus-staging-") as temp:
        stage = Path(temp)
        copied = stage / SNAPSHOT_FILE
        if not database.is_file():
            raise core.Rejected("banco original indisponível")
        source = _open_readonly(database)
        try:
            with closing(sqlite3.connect(copied, timeout=2)) as target, target:
                source.backup(target)
        finally:
            source.close()
        os.chmod(copied, 0o600)
        verified = _scan_history(copied, key)
        fields = {
            "format": 1,
            "generation": verified["generation"],
            "revision_mac": verified["revision_mac"],
            "snapshot_sha256": _hash_file(copied),
            "created_utc": datetime.now(timezone.utc).isoformat(),
        }
        fields["mac"] = core.sign(key, DOMAIN, fields)
        manifest_path = stage / MANIFEST_FILE
        with manifest_path.open("x", encoding="ascii") as output:
            json.dump(fields, output, separators=(",", ":"), sort_keys=True)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(manifest_path, 0o600)
        _sync_file(copied)
        _sync_directory(stage)
        if os.path.lexists(destination):
            raise core.Rejected("destino de snapshot passou a existir")
        os.rename(stage, destination)
        _sync_directory(parent)
    return {"generation": verified["generation"], "directory": str(destination)}


def verify_snapshot(directory, key):
    directory = Path(directory)
    manifest = _read_manifest(directory, key)
    snapshot = directory / SNAPSHOT_FILE
    if not snapshot.is_file():
        raise core.Rejected("arquivo SQLite do snapshot indisponível")
    if not hmac.compare_digest(_hash_file(snapshot), manifest["snapshot_sha256"]):
        raise core.Rejected("digest do snapshot diverge")
    checked = _scan_history(snapshot, key)
    if (checked["generation"] != manifest["generation"]
            or not hmac.compare_digest(
                checked["revision_mac"], manifest["revision_mac"]
            )):
        raise core.Rejected("revisão do snapshot diverge do manifesto")
    return {
        "generation": checked["generation"],
        "revision_mac": checked["revision_mac"],
        "snapshot_sha256": manifest["snapshot_sha256"],
    }


def verify_ancestry(database, key, snapshot_directory):
    """Detect live-DB rollback below a separately retained signed checkpoint."""
    anchor = verify_snapshot(snapshot_directory, key)
    live = _scan_history(
        Path(database), key, requested_generation=anchor["generation"],
    )
    if (live["generation"] < anchor["generation"]
            or live["anchor_revision_mac"] is None
            or not hmac.compare_digest(
                live["anchor_revision_mac"], anchor["revision_mac"]
            )):
        raise core.Rejected("rollback ou divergência diante da âncora")
    return {
        "snapshot_generation": anchor["generation"],
        "live_generation": live["generation"],
        "continuity": True,
    }


def recover_snapshot(directory, key, destination):
    """Recover into a NEW database path only, never overwrite an active DB."""
    anchor = verify_snapshot(directory, key)
    destination = Path(destination)
    if os.path.lexists(destination):
        raise core.Rejected("recuperação exige caminho inexistente")
    if not destination.parent.is_dir():
        raise core.Rejected("diretório de recuperação indisponível")
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as output, (Path(directory) / SNAPSHOT_FILE).open("rb") as source:
            shutil.copyfileobj(source, output, 1024 * 1024)
            output.flush()
            os.fsync(output.fileno())
        checked = _scan_history(destination, key)
        if (checked["generation"] != anchor["generation"]
                or not hmac.compare_digest(
                    checked["revision_mac"], anchor["revision_mac"]
                )):
            raise core.Rejected("recuperação diverge do snapshot")
        _sync_directory(destination.parent)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return {
        "generation": anchor["generation"],
        "recovered_database": str(destination),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m cerberus.snapshot")
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--db", type=Path, default=Path("cerberus.sqlite"))
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help="consistent signed backup")
    create.add_argument("directory", type=Path)
    verify = commands.add_parser("verify", help="verify signed package")
    verify.add_argument("directory", type=Path)
    anchor = commands.add_parser("anchor", help="compare live history with checkpoint")
    anchor.add_argument("directory", type=Path)
    recover = commands.add_parser("recover", help="recover into a NEW database path")
    recover.add_argument("directory", type=Path)
    recover.add_argument("target_db", type=Path)
    args = parser.parse_args(argv)
    os.umask(0o077)
    try:
        key = read_key(args.key)
        if args.command == "create":
            result = create_snapshot(args.db, key, args.directory)
        elif args.command == "verify":
            result = verify_snapshot(args.directory, key)
        elif args.command == "anchor":
            result = verify_ancestry(args.db, key, args.directory)
        else:
            result = recover_snapshot(args.directory, key, args.target_db)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ValueError, OSError, sqlite3.Error, RecursionError) as exc:
        print(f"CERBERUS snapshot recusou a operação ({exc})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
