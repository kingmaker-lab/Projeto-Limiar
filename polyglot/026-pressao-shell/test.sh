#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/bin" "$tmp/proc/pressure" "$tmp/proc/sys/kernel/random"
export SHROUD_PROC_ROOT="$tmp/proc"
PATH="$tmp/bin:$PATH"
export PATH
cat > "$tmp/bin/sleep" <<'FIXTURE'
#!/bin/sh
set -eu
p=$SHROUD_PROC_ROOT
case $CASE in
 normal)
   printf 'some total=100\nfull total=0\n' > "$p/pressure/cpu"
   printf 'some total=125\nfull total=7\n' > "$p/pressure/memory"
   printf 'some total=130\nfull total=11\n' > "$p/pressure/io" ;;
 partial)
   rm "$p/pressure/cpu"
   printf 'some total=126\nsome total=127\nfull total=9\n' > "$p/pressure/memory"
   printf 'some total=99\nfull total=1000000000000000\n' > "$p/pressure/io" ;;
 reboot) printf '%s\n' 22222222-3333-4444-5555-666666666666 > "$p/sys/kernel/random/boot_id" ;;
 wait_failure) exit 1 ;;
esac
FIXTURE
chmod +x "$tmp/bin/sleep"
init() {
    printf '%s\n' 11111111-2222-3333-4444-555555555555 > "$SHROUD_PROC_ROOT/sys/kernel/random/boot_id"
    for x in cpu memory io; do
        printf 'some avg10=0.00 total=100\nfull total=1\n' > "$SHROUD_PROC_ROOT/pressure/$x"
    done
}
verify() {
    out=$(CASE=$1 sh "$here/pressure.sh" --json 1) && rc=0 || rc=$?
    [ "$rc" -eq "$2" ]
    case $out in *11111111*|*22222222*) echo 'boot ID leaked' >&2; exit 1 ;; esac
    [ -z "$3" ] || printf '%s\n' "$out" | grep -Fq "$3"
}
init
verify normal 0 '"cpu_some":{"status":"available","stall_us":0}'
init
verify normal 0 '"io_full":{"status":"available","stall_us":10}'
init
verify partial 0 '"status":"partial"'
init
verify partial 0 '"memory_some":{"status":"reading_unavailable","stall_us":null}'
init
verify partial 0 '"io_some":{"status":"counter_decreased","stall_us":null}'
init
verify partial 0 '"io_full":{"status":"reading_unavailable","stall_us":null}'
init
verify reboot 2 '"cpu_some":{"status":"boot_unverified","stall_us":null}'
init
rm "$SHROUD_PROC_ROOT/sys/kernel/random/boot_id"
verify normal 2 '"status":"unavailable"'
init
verify wait_failure 3 ''
test "$(sh "$here/pressure.sh" --version)" = 'pressao 0.1.0'
sh "$here/pressure.sh" --help | grep -q '^Usage:'
rc=0; sh "$here/pressure.sh" 31 >/dev/null 2>&1 || rc=$?
test "$rc" -eq 1
echo '12 contract checks passed'
