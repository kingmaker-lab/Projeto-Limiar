#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export POLYGLOT_PROC_ROOT="$tmp"
dir="$tmp/self/net"
mkdir -p "$dir"
header='sl local_address rem_address st tx_queue rx_queue tr tm->when retrnsmt uid timeout inode'
row='0: 0100007F:1234 AAAAAAAA:FFFF 01 0 0 0 0 0 123 1'
printf '%s\n%s\n%s\n' "$header" "$row" '1: BBBBBBBB:2222 00000000:0000 0A 0 0 0 0 0 123 2' > "$dir/tcp"
printf '%s\n' "$header" > "$dir/tcp6"
printf '%s\n%s\n' "$header" 'dado invalido' > "$dir/udp"
out=$(sh "$here/visibility.sh" --json)
printf '%s\n' "$out" | grep -Fq '"tcp":{"status":"available","rows":2,"established":1,"listening":1,"other":0}'
printf '%s\n' "$out" | grep -Fq '"tcp6":{"status":"available","rows":0'
printf '%s\n' "$out" | grep -Fq '"udp":{"status":"malformed_table","rows":null}'
printf '%s\n' "$out" | grep -Fq '"udp6":{"status":"source_unavailable","rows":null}'
printf '%s\n' "$out" | grep -Fq '"status":"partial"'
case $out in *AAAA*|*1234*|*2222*) echo 'metadados expostos' >&2; exit 1 ;; esac
printf '%s\n' "$header" | sed 's/rem_address/remote_address/' > "$dir/udp6"
printf '%s\n' "$header" > "$dir/udp"
out=$(sh "$here/visibility.sh")
printf '%s\n' "$out" | grep -Fq '"udp6":{"status":"available","rows":0}'
printf '%s\n' "$out" | grep -Fq '},"status":"available"}'
{ printf '%s\n' "$header"; awk -v s="$row" 'BEGIN { for (i=0;i<20001;i++) print s }'; } > "$dir/tcp"
out=$(sh "$here/visibility.sh")
printf '%s\n' "$out" | grep -Fq '"tcp":{"status":"row_limit","rows":null}'
rc=0; out=$(POLYGLOT_PROC_ROOT="$tmp/not-found" sh "$here/visibility.sh") || rc=$?
test "$rc" -eq 2
printf '%s\n' "$out" | grep -Fq '},"status":"unavailable"}'
rc=0; sh "$here/visibility.sh" --oops >/dev/null 2>&1 || rc=$?
test "$rc" -eq 1
test "$(sh "$here/visibility.sh" --version)" = 'visibilidade 0.1.0'
echo '13 contract checks passed'
