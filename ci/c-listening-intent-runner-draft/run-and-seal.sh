#!/bin/bash
# Future explicit native invocation and exact private D09 stream only.
set -euo pipefail
umask 077
test "$#" = 4
ref="$1"
run="$2"
archive="$3"
cipher="$4"
test "$(git rev-parse HEAD)" = "$ref"
[[ "$ref" =~ ^[0-9a-f]{40}$ && "$run" =~ ^[0-9]{1,20}$ ]]
test ! -e citation-proof && test ! -L citation-proof
test -f "$archive" && test ! -L "$archive"
test "$(shasum -a 256 "$archive" | cut -d' ' -f1)" = 01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b
python3 -I -B - "$cipher" <<'PY'
import pathlib,stat,sys
p=pathlib.Path(sys.argv[1]);root=pathlib.Path.cwd().resolve()
assert p.is_absolute() and p.resolve()==p and not p.exists() and not p.is_symlink()
assert not p.is_relative_to(root) and p.parent.is_dir() and stat.S_IMODE(p.parent.stat().st_mode)==0o700
PY
temp=$(mktemp -d "${TMPDIR:-/tmp}/c-intent-seal.XXXXXXXX")
trap 'rm -rf -- "$temp"' EXIT
tar -C "$temp" -xzf "$archive" age/age
test "$("$temp/age/age" --version)" = v1.3.1
# Pin trusted sealer and all source before the native invocation, even
# if native preparation subsequently fails.
python3 -I -B ci/c-listening-intent-runner-draft/native.py pins --ref "$ref" >"$temp/pins.log" 2>&1
result=pass
bash ci/c-listening-intent-runner-draft/run.sh "$ref" >"$temp/outer-native.log" 2>&1 || result=fail
if [[ ! -d citation-proof && ! -L citation-proof ]]; then
  mkdir -m700 citation-proof
  cp "$temp/outer-native.log" citation-proof/run.log
  result=fail
elif [[ -s "$temp/outer-native.log" ]]; then
  test -f citation-proof/run.log && test ! -L citation-proof/run.log
  cat "$temp/outer-native.log" >>citation-proof/run.log
  result=fail
fi
if [[ "$result" == pass ]]; then
  test "$(grep -xc 'C_INTENT_NATIVE_STRUCTURAL_NATIVE_ONLY_OK' citation-proof/run.log)" = 1 || result=fail
  test "$(grep -c '^D09 ORIGINAL SAMPLE GATE OK ' citation-proof/run.log)" = 1 || result=fail
  test "$(grep -c '^C_INTENT_NATIVE_ORIGINAL_TIME_COVERAGE ' citation-proof/run.log)" = 1 || result=fail
fi
test -d citation-proof && test ! -L citation-proof
test "$(shasum -a 256 ci/d09/seal.py | cut -d' ' -f1)" = 906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f
python3 -I -B ci/d09/seal.py "$result" "$run" "$ref" | "$temp/age/age" --encrypt --recipient age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg -o "$temp/object.age"
test -s "$temp/object.age" && test -f "$temp/object.age" && test ! -L "$temp/object.age"
python3 -I -B - "$temp/object.age" "$cipher" <<'PY'
import os,sys,pathlib,shutil,stat
q=pathlib.Path(sys.argv[1]);p=pathlib.Path(sys.argv[2]);root=pathlib.Path.cwd().resolve()
assert p.is_absolute() and p.resolve()==p and not p.exists() and not p.is_symlink()
assert not p.is_relative_to(root) and p.parent.is_dir() and stat.S_IMODE(p.parent.stat().st_mode)==0o700
with q.open("rb") as src:
    assert src.read(31)==b"age-encryption.org/v1\n-> X25519"
    src.seek(0)
    with p.open("xb") as dest:
        try:
            shutil.copyfileobj(src,dest,1<<20);dest.flush();os.fsync(dest.fileno())
        except BaseException:
            p.unlink(missing_ok=True);raise
PY
printf 'C_INTENT_NATIVE_SEALED %s %s\n' "$result" "$(shasum -a 256 "$cipher" | cut -d' ' -f1)"
test "$result" = pass
