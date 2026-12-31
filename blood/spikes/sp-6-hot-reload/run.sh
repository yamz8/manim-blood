#!/bin/sh
# Reproduce the SP-6 hot-reload experiment. Restores sp6/plug.blood on exit.
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
cd "$root"
out=$(mktemp -d)
backup=$(mktemp)
cp sp6/plug.blood "$backup"
hp=""
cleanup() {
    if [ -n "$hp" ]; then
        kill "$hp" 2>/dev/null || true
        wait "$hp" 2>/dev/null || true
    fi
    cp "$backup" sp6/plug.blood
    rm -f "$backup"
    rm -rf "$out"
}
trap cleanup EXIT

elapsed_ms() {
    start=$(date +%s%N)
    "$@"
    end=$(date +%s%N)
    echo "ELAPSED_MS $(( (end - start) / 1000000 ))"
}

wait_for() {
    i=0
    while [ "$i" -lt 400 ]; do
        if [ -f "$1" ]; then
            return 0
        fi
        i=$((i + 1))
        sleep 0.05
    done
    echo "timed out waiting for $1" >&2
    return 1
}

echo "=== blood check ==="
blood check
echo "=== blood lint ==="
blood lint
echo "=== blood test ==="
blood test

echo "=== host --dev --export-rt ==="
elapsed_ms blood build sp6host.main --dev --export-rt -o "$out/host"

echo "=== dylib v1 --dev --emit dylib --state-type sp6.State ==="
elapsed_ms blood build sp6.main --dev --emit dylib --state-type sp6.State -o "$out/v1.so"
echo "=== dylib v1 warm noop ==="
elapsed_ms blood build sp6.main --dev --emit dylib --state-type sp6.State -o "$out/v1.so"

mkdir -p "$out/ctl"
"$out/host" "$out/ctl" "$out/v1.so" "$out/v2.so" "$out/v3.so" >"$out/host.out" 2>"$out/host.err" &
hp=$!
wait_for "$out/ctl/ready1"

echo "=== dylib v2 body change, host still running ==="
cp versions/plug_v2.blood sp6/plug.blood
elapsed_ms blood build sp6.main --dev --emit dylib --state-type sp6.State -o "$out/v2.so"
: >"$out/ctl/go1"
wait_for "$out/ctl/ready2"

echo "=== dylib v3 layout change, host still running ==="
cp versions/plug_v3.blood sp6/plug.blood
elapsed_ms blood build sp6.main --dev --emit dylib --state-type sp6.State -o "$out/v3.so"
: >"$out/ctl/go2"
set +e
wait "$hp"
host_rc=$?
set -e
hp=""
echo "HOST_RC $host_rc"

echo "=== host stdout ==="
cat "$out/host.out"
echo "=== host stderr ==="
cat "$out/host.err"
echo "=== result ==="
cat "$out/ctl/result"
echo "=== sidecars ==="
echo "v1 $(cat "$out/v1.so.state-abi.json")"
echo "v2 $(cat "$out/v2.so.state-abi.json")"
echo "v3 $(cat "$out/v3.so.state-abi.json")"

echo "=== unload probe (separate process; may crash) ==="
set +e
"$out/host" unload "$out/v1.so" >"$out/unload.out" 2>"$out/unload.err"
unload_rc=$?
set -e
echo "UNLOAD_RC $unload_rc"
echo "=== unload stderr ==="
cat "$out/unload.err"

echo "=== string probe (separate process; may crash) ==="
set +e
"$out/host" strings "$out/v1.so" "$out/ctl/strings" >"$out/strings.out" 2>"$out/strings.err"
strings_rc=$?
set -e
echo "STRINGS_RC $strings_rc"
echo "=== strings result ==="
if [ -f "$out/ctl/strings" ]; then
    cat "$out/ctl/strings"
fi
echo "=== strings stderr ==="
cat "$out/strings.err"

echo "=== host without --export-rt ==="
elapsed_ms blood build sp6host.main --dev -o "$out/host-plain"
set +e
"$out/host-plain" unload "$out/v1.so" >"$out/plain.out" 2>"$out/plain.err"
plain_rc=$?
set -e
echo "PLAIN_RC $plain_rc"
sed "s|$out|<tmp>|g" "$out/plain.err"

echo "=== same-path swap (rebuild onto the mapped file) ==="
mkdir -p "$out/ctl2"
"$out/host" "$out/ctl2" "$out/v1.so" "$out/v1.so" "$out/v1.so" >"$out/same.out" 2>"$out/same.err" &
hp=$!
wait_for "$out/ctl2/ready1"
cp versions/plug_v2.blood sp6/plug.blood
elapsed_ms blood build sp6.main --dev --emit dylib --state-type sp6.State -o "$out/v1.so"
cp "$backup" sp6/plug.blood
: >"$out/ctl2/go1"
wait_for "$out/ctl2/ready2"
kill "$hp" 2>/dev/null || true
wait "$hp" 2>/dev/null || true
hp=""
echo "=== same-path result ==="
cat "$out/ctl2/result"
