#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

cc -std=c11 -O2 "$root"/016-prisma-c/{histogram,main}.c -o "$work/prisma"
c++ -std=c++17 -O2 "$root"/017-kairos-cpp/{schedule,main}.cpp -o "$work/kairos"
(cd "$root/018-orbita-go" && go build -buildvcs=false -o "$work/orbita" .)
javac -d "$work" "$root"/020-viaduto-java/{Main,Network}.java
mkdir "$work/tree"

awk 'BEGIN {print "P2\n1000 1000\n255"; for(i=0;i<1000000;i++) print i%256}' > "$work/image"
awk 'BEGIN {for(i=0;i<100000;i++) print "job" i, i, i+3, i%37+1}' > "$work/schedule"
awk 'BEGIN {printf "{\"n0\":[]"; for(i=1;i<10000;i++) printf ",\"n%d\":[\"n%d\"]",i,i-1; print "}"}' > "$work/dag"
awk 'BEGIN {for(i=0;i<19999;i++) print "n" i,"n" i+1,1}' > "$work/sparse"
awk 'BEGIN {for(i=0;i<300;i++) for(j=0;j<300;j++) if(i!=j) print "n" i,"n" j,(j==i+1 ? 1 : 1000)}' > "$work/dense"
awk 'BEGIN {for(i=0;i<200000;i++) printf "{\"service\":\"s%d\",\"status\":%d,\"ms\":%d}\n",i%32,(i%11?200:503),i%15000}' > "$work/log"
for ((i=0; i<3000; i++)); do printf '%s\n' "$i" > "$work/tree/$i"; done

measure() {
    local name=$1 input=$2
    shift 2
    env time -q -f '%e %M' -o "$work/sample" "$@" < "$input" > /dev/null
    local elapsed rss
    read -r elapsed rss < "$work/sample"
    jq -cn --arg workload "$name" --argjson seconds "$elapsed" --argjson rss_kib "$rss" \
        '{workload:$workload, seconds:$seconds, rss_kib:$rss_kib}'
}
{
    measure prisma_p2_1m "$work/image" "$work/prisma"
    measure kairos_100k "$work/schedule" "$work/kairos"
    measure orbita_chain_10k "$work/dag" "$work/orbita"
    measure viaduto_sparse_20k "$work/sparse" java -cp "$work" Main n0 n19999
    measure viaduto_dense_300 "$work/dense" java -cp "$work" Main n0 n299
    measure vigia_200k "$work/log" node "$root/021-vigia-js/main.mjs"
    measure inventario_3k /dev/null bash "$root/023-inventario-bash/inventory.sh" "$work/tree"
} > "$work/results"
jq -n --slurpfile results "$work/results" \
    --arg commit "$(git -C "$root" rev-parse HEAD 2>/dev/null || printf 'unknown')" \
    --arg platform "$(uname -sm)" --arg os "$(sed -n 's/^PRETTY_NAME="\(.*\)"/\1/p' /etc/os-release)" \
    --arg cc "$(cc --version | sed -n '1p')" --arg cxx "$(c++ --version | sed -n '1p')" \
    --arg go "$(go version)" --arg java "$(java -version 2>&1 | sed -n '1p')" --arg node "$(node --version)" \
    --arg bash "$BASH_VERSION" --arg coreutils "$(sha256sum --version | sed -n '1p')" \
    '{version:1, commit:$commit, platform:$platform, os:$os, flags:{c:"-std=c11 -O2",cpp:"-std=c++17 -O2",go:"-buildvcs=false"}, runtimes:{$cc,$cxx,$go,$java,$node,$bash,$coreutils}, results:$results}'
