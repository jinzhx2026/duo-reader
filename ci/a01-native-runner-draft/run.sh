#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 0
out=citation-proof
test ! -e "$out" && test ! -L "$out"
adapter=ci/a01-native-runner-draft/capture.py
# The A01 source-only preparer requires absolutely pristine checkout. The
# private preliminary log lives outside it and is transferred only afterwards.
prelog=$(mktemp "${RUNNER_TEMP:?}/a01-prepare.XXXXXXXX")
trap 'rm -f -- "$prelog"' EXIT
rc=0
(
  [[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || exit 1
  [[ "${DEVELOPER_DIR:-}" == /Applications/Xcode_27.3.app/Contents/Developer ]] || exit 1
  python3 -I -B "$adapter" prepare
) >"$prelog" 2>&1 || rc=1
if [[ ! -e "$out" && ! -L "$out" ]]; then mkdir -m 700 "$out"; fi
test -d "$out" && test ! -L "$out" && test ! -e "$out/run.log" && test ! -L "$out/run.log"
cat "$prelog" > "$out/run.log"
printf 'A01 source preparation exit=%s\n' "$rc" >> "$out/run.log"
rm -f -- "$prelog"
trap - EXIT
exec >>"$out/run.log" 2>&1
test "$rc" = 0
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
[[ "$(xcodegen --version)" =~ ^(Version:\ )?2\.46\.0$ ]]
private=$(mktemp -d "${RUNNER_TEMP:?}/a01-decoder.XXXXXXXX")
private=$(python3 -I -B -c 'import pathlib,sys;print(pathlib.Path(sys.argv[1]).resolve())' "$private")
export D09_PREFLIGHT_DECODER_DIR="$private"
PHONE_UDID=''
cleanup() {
  rc=$?
  trap - EXIT
  if [[ -n "$PHONE_UDID" ]]; then
    if ! python3 -I -B "$adapter" cleanup "$PHONE_UDID"; then rc=1; fi
  fi
  rm -rf -- "$private"
  exit "$rc"
}
trap cleanup EXIT
# One exact decoder compile before allocating the disposable simulator.
python3 -I -B "$adapter" decoder compile
python3 -I -B "$adapter" fixture
PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)
export PHONE_UDID
python3 -I -B "$adapter" created "$PHONE_UDID"
python3 -I -B -c 'import subprocess;subprocess.run(["xcodegen","generate"],check=True,timeout=90)'
python3 -I -B "$adapter" generated
python3 -I -B "$adapter" build "$PHONE_UDID"
python3 -I -B "$adapter" build-pins
python3 -I -B "$adapter" boot "$PHONE_UDID"
rc=0
python3 -I -B "$adapter" record || rc=1
python3 -I -B -c 'import subprocess;subprocess.run(["xcrun","xcresulttool","get","test-results","summary","--path","citation-proof/Phone.xcresult"],check=True,timeout=60)' > "$out/summary.json" || rc=1
python3 -I -B -c 'import subprocess;subprocess.run(["xcrun","xcresulttool","get","test-results","tests","--path","citation-proof/Phone.xcresult"],check=True,timeout=60)' > "$out/native-tests.json" || rc=1
test "$rc" = 0
python3 -I -B "$adapter" decoder decode
# Clear exact lease before gate; cleanup never silently retries a failed command.
# If explicit cleanup fails, don't invoke it a second time from trap.
uid=$PHONE_UDID; PHONE_UDID=''
python3 -I -B "$adapter" cleanup "$uid"
python3 -I -B "$adapter" gate
