#!/bin/bash
# Dormant provider-neutral runner for the existing isolated CI checkout.
# Only explicit, authorized free provider jobs may invoke it.
set +x
set -euo pipefail
umask 077
test "$#" = 2
provider=$1
case_name=$2
case "$case_name" in
  probe|txt|cancel|epub|docx|pdf-dual) ;;
  *) exit 2 ;;
esac
case "$provider" in
  codemagic)
    test "${CM_BRANCH:-}" = ci-mac-27-3
    test "${CM_PULL_REQUEST:-}" = false
    test "${CM_TRIGGER_SOURCE:-}" = api
    test "$(git rev-parse HEAD)" = "${CM_COMMIT:-}"
    label=${CM_BUILD_ID:-}
    [[ "$label" =~ ^[0-9a-f]{24}$ ]]
    run=$(python3 -I -B -c 'import sys; print(int(sys.argv[1][-16:],16))' "$label")
    ;;
  circleci)
    test "${CIRCLE_BRANCH:-}" = ci-mac-27-3
    test -z "${CIRCLE_PULL_REQUEST:-}"
    test "$(git rev-parse HEAD)" = "${CIRCLE_SHA1:-}"
    label=${CIRCLE_BUILD_NUM:-}
    [[ "$label" =~ ^[0-9]{1,20}$ ]]
    run=$label
    ;;
  *) exit 2 ;;
esac
# Read-only public checkout, exact reviewed integrated product.
rev=3f44cdab7687df2b8fbd72ca7e1e49435db05aca
recipient=age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg
output="$(pwd -P)/portable-output"
test ! -e "$output"
mkdir -m 700 "$output"
exec 3>&1
exec >/dev/null 2>&1
phase=INPUTS
trap 'printf "%s FAIL\n" "$phase" >&3' ERR
temp=$(mktemp -d "${TMPDIR:-/tmp}/duo-portable.XXXXXXXX")
trap 'cd /; rm -rf -- "$temp"' EXIT
cd "$temp"
git init -q reader
cd reader
GIT_TERMINAL_PROMPT=0 git -c credential.helper= fetch -q --no-tags --depth=64 https://github.com/jinzhx2026/duo-reader.git "$rev"
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$rev"
python3 -B ci/format-candidates/check_combined.py --ref HEAD --integrated 3>&-
test -z "$(git status --short --untracked-files=all)"
python3 -I -B - 3>&- <<'PY'
import sys
sys.path.insert(0, "ci/d09")
import d09
d09.verify_combined()
PY
printf 'PINNED %s %s %s %s %s\n' "$provider" "$label" "$run" "$rev" "$case_name" >&3
phase=TOOLCHAIN
# Both vendor manifests use Xcode-27.3.app (hyphen); require exact build.
export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer
test -d "$DEVELOPER_DIR"
python3 -I -B - 3>&- <<'PY'
import sys
sys.path.insert(0, "ci")
import compile_inner_ticks as c
c.xcode()
c.metal()
c.generator_fetch()
c.generator_install()
PY
printf 'TOOLCHAIN OK\n' >&3
phase=RUNTIME
python3 -I -B - 3>&- <<'PY'
import json, subprocess as sp
raw=sp.check_output(["xcrun","simctl","list","runtimes","-j"],timeout=75)
if not any(x["identifier"]=="com.apple.CoreSimulator.SimRuntime.iOS-27-3"
           and x["version"]=="27.3" and x.get("isAvailable") is True
           for x in json.loads(raw)["runtimes"]):
    raise SystemExit(1)
PY
printf 'RUNTIME OK\n' >&3
phase=ENCRYPTOR
curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 \
  https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
tar -C .. -xzf ../age.tgz age/age
test "$(../age/age --version)" = v1.3.1
phase=NATIVE
result=pass
case "$case_name" in
  probe)
    # Empty device only; no app installation or product acceptance.
    mkdir -m 700 citation-proof
    python3 -I -B - 3>&- >citation-proof/run.log 2>&1 <<'PY' || result=fail
import json, subprocess as s, sys, re
from pathlib import Path
sys.path.insert(0,"ci")
import record_shelf76 as m
sim=["xcrun","simctl"]
def call(*args,timeout=90):
    return s.check_output([*sim,*args],text=True,stderr=s.STDOUT,timeout=timeout).strip()
udid=call("create","DuoPortableProbe","com.apple.CoreSimulator.SimDeviceType.iPhone-Duo","com.apple.CoreSimulator.SimRuntime.iOS-27-3")
try:
    call("bootstatus",udid,"-b",timeout=240)
    assert call("getenv",udid,"SIMULATOR_MODEL_IDENTIFIER")=="iPhone19,4"
    assert call("getenv",udid,"SIMULATOR_RUNTIME_VERSION")=="27.3"
    rows=json.loads(call("list","devices","-j"))["devices"]["com.apple.CoreSimulator.SimRuntime.iOS-27-3"]
    assert any(x["udid"]==udid and x["state"]=="Booted" and x.get("isAvailable") is True for x in rows)
    mapping=call("io",udid,"enumerate")
    Path("citation-proof/displays.txt").write_text(mapping)
    outer,inner=m.display(mapping),m.display(mapping,"LCD-1")
    assert outer!=inner
    print("DUO_BOOT_TWO_DISPLAYS_OK",flush=True)
finally:
    call("shutdown",udid)
    call("delete",udid)
    all_rows=json.loads(call("list","devices","-j"))["devices"]
    assert not any(x["udid"]==udid for group in all_rows.values() for x in group)
    print("DUO_CLEANUP_OK",flush=True)
PY
    # Probe uses a purpose-specific small receipt with no raw movie claims.
    phase=SEAL
    python3 -I -B - "$result" "$run" "$rev" <<'PY' | ../age/age --encrypt --recipient "$recipient" -o ../private.age 3>&-
import sys,json,hashlib,base64
from pathlib import Path
logs = Path("citation-proof/run.log").read_bytes()
mapping = Path("citation-proof/displays.txt")
assert len(logs) <= 128 * 1024 and (not mapping.exists() or mapping.stat().st_size <= 128 * 1024)
payload = json.dumps({"result":sys.argv[1],"run":sys.argv[2],"commit":sys.argv[3],
                      "check":"duo-blank-provider-v1",
                      "log":base64.b64encode(logs).decode(),
                      "display":base64.b64encode(mapping.read_bytes() if mapping.exists() else b"").decode()},sort_keys=True)
print(payload)
PY
    ;;
  *)
    case "$case_name" in
      txt) args=(ci/d09/run.sh --combined-hevc) ;;
      cancel) args=(ci/d09/run.sh --combined-cancel) ;;
      epub) args=(ci/epub-d09/run.sh --combined) ;;
      docx)
        # The exact SDK/build was checked above. Adapt only the known host
        # checkout path guard; the product, fixtures and native checks stay pinned.
        python3 -I -B - 3>&- <<'PY_DOCX_PATH'
from pathlib import Path
import hashlib
p = Path("ci/docx-matrix/run_host.sh")
raw = p.read_bytes()
if hashlib.sha256(raw).hexdigest() != "fe8fb8f7f666718856dd33797f50ca6ac45e7624ee5024245a62e05ada39ae6b":
    raise SystemExit("DOCX host path preimage drift")
old = b'test "${DEVELOPER_DIR:-}" = /Applications/Xcode_27.3.app/Contents/Developer'
new = b"""case "${DEVELOPER_DIR:-}" in
  /Applications/Xcode_27.3.app/Contents/Developer|/Applications/Xcode-27.3.app/Contents/Developer) ;;
  *) exit 1 ;;
esac"""
if raw.count(old) != 1:
    raise SystemExit("DOCX host path occurrence drift")
out = raw.replace(old, new)
if hashlib.sha256(out).hexdigest() != "51b11fb09058082e4456319796e1cdcdf9ebefec586ac618a7e3fb027f75f856":
    raise SystemExit("DOCX host path postimage drift")
p.write_bytes(out)
PY_DOCX_PATH
        args=(ci/docx-d09/run.sh --combined)
        ;;
      pdf-dual) args=(ci/pdf-dual-d09/run.sh) ;;
    esac
    env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" \
      LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" \
      GIT_TERMINAL_PROMPT=0 bash "${args[@]}" 3>&- || result=fail
    phase=SEAL
    python3 -I -B ci/d09/seal.py "$result" "$run" "$rev" 3>&- | \
      ../age/age --encrypt --recipient "$recipient" -o ../private.age 3>&-
    ;;
esac
test -s ../private.age && test -f ../private.age && test ! -L ../private.age
mv ../private.age "$output/object.age"
printf '%s\n' "$result" >"$output/outcome"
printf 'SEALED %s\n' "$(shasum -a 256 "$output/object.age" | cut -d' ' -f1)" >&3
printf 'SEAL OK %s\n' "$result" >&3
