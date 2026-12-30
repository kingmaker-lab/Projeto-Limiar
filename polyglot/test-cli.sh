#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$root"

expect() {
    local code=$1 actual=0
    shift
    "$@" > "$work/output" 2> "$work/error" || actual=$?
    if [[ "$actual" != "$code" ]]; then
        printf 'Expected status %s, got %s from %s\n' "$code" "$actual" "$*" >&2
        cat "$work/output" "$work/error" >&2
        return 1
    fi
}

cc -std=c11 -Wall -Wextra -Werror 016-prisma-c/{histogram,main}.c -o "$work/prisma"
(cd 018-orbita-go && go build -buildvcs=false -o "$work/orbita" .)
javac -d "$work" 020-viaduto-java/{Network,Main}.java
prisma=("$work/prisma")
orbita=("$work/orbita")
viaduto=(java -cp "$work" Main)
balanca=(ruby 019-balanca-ruby/main.rb)
vigia=(node 021-vigia-js/main.mjs)
sincronia=(perl 025-sincronia-perl/main.pl)

for option in --help --version; do
    for tool in prisma orbita viaduto balanca vigia sincronia; do
        case $tool in
            prisma) expect 0 "${prisma[@]}" "$option" ;;
            orbita) expect 0 "${orbita[@]}" "$option" ;;
            viaduto) expect 0 "${viaduto[@]}" "$option" ;;
            balanca) expect 0 "${balanca[@]}" "$option" ;;
            vigia) expect 0 "${vigia[@]}" "$option" ;;
            sincronia) expect 0 "${sincronia[@]}" "$option" ;;
        esac
    done
done

expect 0 "${prisma[@]}" --json < 016-prisma-c/example.pgm
jq -e '. == {width:2,height:2,p50:20,p95:255,bins:[[0,1],[20,2],[255,1]]}' "$work/output"
expect 1 "${prisma[@]}" <<< 'P5 1 1 255'
expect 2 "${orbita[@]}" --json <<< '{"a":["b"],"b":["a"],"blocked":["a"]}'
jq -e '.cycle == ["a","b","a"]' "$work/output"
expect 1 "${orbita[@]}" <<< '{"a":["missing"]}'
expect 0 "${viaduto[@]}" --json A B < 020-viaduto-java/example.txt
jq -e '. == {cost:5,path:["A","C","B"]}' "$work/output"
expect 2 "${viaduto[@]}" --json B A < 020-viaduto-java/example.txt
jq -e '.error == "unreachable"' "$work/output"
expect 1 "${viaduto[@]}" A B <<< 'A B -1'
expect 2 "${balanca[@]}" --json <<< $'transaction,account,debit_cents,credit_cents\na,cash,1,0'
jq -e '. == {error:"unbalanced",transactions:["a"]}' "$work/output"
expect 3 "${balanca[@]}" "$work/missing.csv"
expect 0 "${vigia[@]}" --json 021-vigia-js/example.ndjson
jq -e '.[0].p95_upper_ms == 100 and .[0].errors == 1' "$work/output"
expect 1 "${vigia[@]}" <<< 'invalid'
expect 3 "${vigia[@]}" "$work/missing.ndjson"
awk 'BEGIN {for(i=0;i<4097;i++) printf "x"}' > "$work/oversized"
expect 1 "${vigia[@]}" "$work/oversized"
grep -Fq 'line exceeds 4096' "$work/error"
expect 1 "${sincronia[@]}" -2000 < 025-sincronia-perl/example.srt
