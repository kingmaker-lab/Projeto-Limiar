#!/bin/sh
# Read-only counter for the current Linux network namespace.
set -eu
LC_ALL=C
export LC_ALL
case "$#:${1-}" in
    0:|1:--json) ;;
    1:--help) printf '%s\n' 'Uso: sh visibility.sh [--json]'; exit 0 ;;
    1:--version) printf '%s\n' 'visibilidade 0.1.0'; exit 0 ;;
    *) echo 'Argumento inválido.' >&2; exit 1 ;;
esac
proc=${POLYGLOT_PROC_ROOT-/proc}
case $proc in /*) ;; *) echo 'Raiz proc precisa ser absoluta.' >&2; exit 1 ;; esac

ok=0
comma=
printf '{"schema_version":1,"scope":"current_network_namespace","tables":{'
for proto in tcp tcp6 udp udp6; do
    p=$proc/self/net/$proto
    kind=udp
    case $proto in tcp*) kind=tcp ;; esac
    # Require the header even for an empty socket table. Never print input rows.
    if [ ! -f "$p" ] || [ ! -r "$p" ]; then
        entry='{"status":"source_unavailable","rows":null}'
    else
        code=0
        entry=$(awk -v kind="$kind" '
          NR==1 {
              if ($1!="sl" || $2!="local_address" ||
                  ($3!="rem_address" && $3!="remote_address") || $4!="st") bad=1
              next
          }
          NR>20001 { capped=1; exit }
          {
              if (NF<10 || $1 !~ /^[0-9]+:$/ || $4 !~ /^[0-9A-Fa-f][0-9A-Fa-f]$/) bad=1
              rows++
              s=toupper($4)
              if (s=="01") established++
              if (s=="0A") listening++
          }
          END {
              if (capped) exit 42
              if (bad || NR==0) exit 43
              printf "{\"status\":\"available\",\"rows\":%d", rows
              if (kind=="tcp")
                  printf ",\"established\":%d,\"listening\":%d,\"other\":%d", established,listening,rows-established-listening
              printf "}"
          }
        ' "$p" 2>/dev/null) || code=$?
        case $code in
            0) ok=$((ok + 1)) ;;
            42) entry='{"status":"row_limit","rows":null}' ;;
            43) entry='{"status":"malformed_table","rows":null}' ;;
            *) entry='{"status":"source_unavailable","rows":null}' ;;
        esac
    fi
    printf '%s"%s":%s' "$comma" "$proto" "$entry"
    comma=,
done
case $ok in 4) status=available ;; 0) status=unavailable ;; *) status=partial ;; esac
printf '},"status":"%s"}\n' "$status"
[ "$ok" -gt 0 ] || exit 2
