#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1
ref=$1
[[ "$ref" =~ ^[0-9a-f]{40}$ ]]
test "$(git rev-parse HEAD)" = "$ref"
test ! -e citation-proof && test ! -L citation-proof
scratch=$(mktemp -d "${TMPDIR:-/tmp}/e02-run.XXXXXXXX")
scratch=$(cd "$scratch" && pwd -P)
trap 'rm -rf -- "$scratch"' EXIT
out=citation-proof
adapter=ci/e02-continuous-host-draft/host.py
# Combined35 requires a clean entire checkout. Keep setup logs outside until
# actual exact source preparation is complete, including on failure.
rc=0
(
  set -e
  python3 -I -B ci/combined35-compile-draft/run.py check --ref "$ref" &&
  python3 -I -B ci/combined35-compile-draft/run.py prepare --ref "$ref"
) > "$scratch/source.log" 2>&1 || rc=$?
mkdir -m 700 "$out"
cp "$scratch/source.log" "$out/run.log"
exec >>"$out/run.log" 2>&1
test "$rc" = 0
python3 -I -B "$adapter" prepare "$ref"
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
mkdir -m 700 "$scratch/decoder"
export D09_PREFLIGHT_DECODER_DIR="$scratch/decoder"
python3 -I -B "$adapter" compile
PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)
[[ "$PHONE_UDID" =~ ^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$ ]]
export PHONE_UDID
readonly PHONE_UDID
cleanup() {
  rc=$?
  trap - EXIT
  if ! python3 -I -B "$adapter" cleanup "$PHONE_UDID"; then rc=1; fi
  rm -rf -- "$scratch"
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -I -B "$adapter" created "$PHONE_UDID"
python3 -I -B "$adapter" build "$PHONE_UDID"
python3 -I -B - <<'BOOT'
import json,os,sys
sys.path[:0]=['ci/start-ab','ci']
import ab,record_phone_layout as ph
r=dict(uuid=os.environ['PHONE_UDID'].lower(),runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-3')
try:ab.boot_device(os.environ['PHONE_UDID'],r,ph,retry_list=True)
finally:print('E02_BOOT',json.dumps(r,sort_keys=True),flush=True)
BOOT
set -- build/Build/Products/DuoReader*.xctestrun
test "$#" = 1 && test -f "$1"
rc=0
python3 -I -B "$adapter" record "$1" || rc=1
python3 -I -B "$adapter" results || rc=1
test "$rc" = 0
python3 -I -B "$adapter" record-binding "$ref"
python3 -I -B "$adapter" decode
# Strict first exact UUID cleanup, never retry/relabel timeout.
trap 'rm -rf -- "$scratch"' EXIT
python3 -I -B "$adapter" cleanup "$PHONE_UDID"
python3 -I -B "$adapter" gate "$ref"
