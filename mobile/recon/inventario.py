"""Importa inventários e agrupa URLs históricas a partir de arquivos locais."""

import argparse
from collections import defaultdict
import ipaddress
import json
from pathlib import Path
import sys
from urllib.parse import unquote_plus, urlsplit

from recon import origin, read_origins

FORMATS = {"subfinder": "host", "dnsx": "host", "httpx": "url"}


def records(path, transform):
    with path.open(encoding="utf-8") as source:
        for number, line in enumerate(source, 1):
            value = line.strip()
            if not value or value.startswith("#"):
                continue
            try:
                yield transform(value)
            except (ValueError, RecursionError):
                raise ValueError(f"{path}, linha {number}: entrada inválida") from None


def hostname(value):
    if "%" in value:
        raise ValueError("esperado um host sem identificador de zona")
    try:
        return ipaddress.ip_address(value).compressed
    except ValueError:
        if ":" in value or "/" in value:
            raise ValueError("esperado um host")
        return urlsplit(origin("https://" + value, scope=True)).hostname


def inventory_values(source, path):
    field = FORMATS[source]

    def convert(line):
        entry = json.loads(line)
        value = entry.get(field) if isinstance(entry, dict) else None
        if not isinstance(value, str):
            raise ValueError("campo ausente")
        return origin(value) if field == "url" else hostname(value)

    return records(path, convert)


def import_inventory(args):
    kind = "origins" if args.source == "httpx" else "hosts"
    unique = sorted(set(inventory_values(args.source, args.file)))
    return {"schema": 1, "source": args.source, kind: unique}


def consolidate(args):
    groups = {"hosts": defaultdict(set), "origins": defaultdict(set)}
    for source, filename in args.entrada:
        if source not in FORMATS:
            raise ValueError("fonte inválida. Use subfinder, dnsx ou httpx")
        kind = "origins" if source == "httpx" else "hosts"
        for value in inventory_values(source, Path(filename)):
            groups[kind][value].add(source)
    return {
        "schema": 1,
        **{kind: [{"value": value, "sources": sorted(sources)}
                  for value, sources in sorted(entries.items())]
           for kind, entries in groups.items()},
    }


def map_routes(args):
    scope = read_origins(args.scope, scope=True)
    if not scope:
        raise ValueError("o arquivo de escopo está vazio")

    def convert(value):
        normalized = origin(value)
        return (normalized, urlsplit(value)) if normalized in scope else (None, None)

    grouped = defaultdict(set)
    unmatched = 0
    for normalized, url in records(args.file, convert):
        if normalized is None:
            unmatched += 1
            continue
        route = grouped[(normalized, url.path or "/")]
        for part in url.query.split("&"):
            name = unquote_plus(part.partition("=")[0], errors="strict")
            if name:
                route.add(name)
    return {
        "schema": 1,
        "unmatched_input_lines": unmatched,
        "routes": [{"origin": base, "path": path, "parameters": sorted(names)}
                   for (base, path), names in sorted(grouped.items())],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser("importar", help="importa JSONL já coletado")
    ingest.add_argument("source", choices=FORMATS)
    ingest.add_argument("file", type=Path)
    merge = commands.add_parser("consolidar", help="deduplica inventários de múltiplas fontes")
    merge.add_argument("--entrada", nargs=2, action="append", required=True,
                       metavar=("FONTE", "ARQUIVO"), help="repita para cada arquivo JSONL")
    routes = commands.add_parser("rotas", help="agrupa URLs HTTP(S) de uma lista de texto")
    routes.add_argument("file", type=Path)
    routes.add_argument("--scope", required=True, type=Path)
    args = parser.parse_args()
    try:
        handlers = {"importar": import_inventory, "consolidar": consolidate, "rotas": map_routes}
        result = handlers[args.command](args)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError) as exc:
        print(f"inventario: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
