#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 0
out=citation-proof
test ! -e "$out" && test ! -L "$out"
mkdir -m 700 "$out"
exec >"$out/run.log" 2>&1
adapter=ci/d04-native-runner-draft/capture.py
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]]
[[ "${DEVELOPER_DIR:-}" == /Applications/Xcode_27.3.app/Contents/Developer ]]
# Compiler support already pinned/installed by separately reviewed outer job.
python3 -I -B "$adapter" prepare
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
[[ "$(xcodegen --version)" =~ ^(Version:\ )?2\.46\.0$ ]]
private=$(mktemp -d "${RUNNER_TEMP:?}/d04-decoder.XXXXXXXX")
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
