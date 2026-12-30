#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$root"
(cd 026-pressao-shell && sh -n pressure.sh && sh test.sh)
(cd 027-avd-preflight-python && python3 -B -m unittest -v && python3 -B main.py --help)
(cd 028-mediana-python && python3 -B -m unittest -v && python3 -B mediana.py --help)
(cd 029-rastro-integracao-node && node --test test.mjs && node main.mjs --json < example.json)
(cd 030-visibilidade-shell && sh -n visibility.sh && sh test.sh)
