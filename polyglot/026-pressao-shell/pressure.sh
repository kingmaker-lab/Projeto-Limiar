#!/bin/sh
# Standalone, read-only sampler for the visible system-wide Linux PSI view.
set -eu
LC_ALL=C
export LC_ALL
usage() {
    printf '%s\n' 'Usage: sh pressure.sh [--json] [SECONDS: 1..30]'
}
case ${1-} in
    --help) usage; exit 0 ;;
    --version) printf '%s\n' 'pressao 0.1.0'; exit 0 ;;
    --json) shift ;;
esac
if [ "$#" -gt 1 ]; then usage >&2; exit 1; fi
delay=${1-2}
case $delay in
    [1-9]|[12][0-9]|30) ;;
    *) usage >&2; exit 1 ;;
esac
proc=${SHROUD_PROC_ROOT-/proc}
case $proc in /*) ;; *) echo 'proc root must be absolute' >&2; exit 1 ;; esac

boot() {
    path=$proc/sys/kernel/random/boot_id
    [ -f "$path" ] && [ -r "$path" ] || return 0
    awk '
      NR == 1 && length($0) == 36 && split($0,a,"-") == 5 &&
      length(a[1]) == 8 && length(a[2]) == 4 && length(a[3]) == 4 &&
      length(a[4]) == 4 && length(a[5]) == 12 &&
      $0 !~ /[^0-9a-f-]/ { id=$0 }
      END { if (NR == 1 && id != "") print id }
    ' "$path" 2>/dev/null || :
}

sample() {
    for resource in cpu memory io; do
        path=$proc/pressure/$resource
        if [ -f "$path" ] && [ -r "$path" ]; then
            awk -v r="$resource" '
                $1 == "some" || $1 == "full" {
                    kind=$1
                    seen[kind]++
                    for (i=2; i<=NF; i++) if ($i ~ /^total=/) {
                        count[kind]++
                        value[kind]=substr($i,7)
                    }
                }
                function emit(k, v) {
                    v=value[k]
                    if (seen[k]==1 && count[k]==1 &&
                        v ~ /^[0-9]+$/ && length(v)<=15)
                        printf "%s_%s %.0f\n",r,k,v+0
                }
                END { emit("some"); if (r != "cpu") emit("full") }
            ' "$path" 2>/dev/null || :
        fi
    done
}

first_boot=$(boot)
before=$(sample)
sleep "$delay" || exit 3
after=$(sample)
last_boot=$(boot)
same=no
if [ -n "$first_boot" ] && [ "$first_boot" = "$last_boot" ]; then same=yes; fi

printf '%s\n' "$before" '---' "$after" |
awk -v delay="$delay" -v same="$same" '
    $0=="---" { phase=1; next }
    NF==2 {
        if (phase) new[$1]=$2
        else old[$1]=$2
    }
    BEGIN { split("cpu_some memory_some memory_full io_some io_full",keys," ") }
    END {
        for (i=1;i<=5;i++) {
            k=keys[i]
            value[i]="null"
            if (same!="yes") reason[i]="boot_unverified"
            else if (!(k in new) || !(k in old)) reason[i]="reading_unavailable"
            else if ((new[k]+0)<(old[k]+0)) reason[i]="counter_decreased"
            else {
                value[i]=sprintf("%.0f",(new[k]+0)-(old[k]+0))
                reason[i]="available"
                ok++
            }
        }
        printf "{\"schema_version\":1,\"scope\":\"visible_system_psi\",\"sleep_seconds\":%d,\"status\":\"%s\",\"metrics\":{",delay,(ok==5?"available":ok?"partial":"unavailable")
        for (i=1;i<=5;i++)
            printf "%s\"%s\":{\"status\":\"%s\",\"stall_us\":%s}",(i==1?"":","),keys[i],reason[i],value[i]
        print "}}"
        if (!ok) exit 2
    }
'
