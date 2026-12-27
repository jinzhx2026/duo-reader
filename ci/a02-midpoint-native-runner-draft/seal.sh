#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 3
result="$1"; age_bin="$2"; transfer="$3"
case "$result" in pass|fail) ;; *) exit 2;; esac
test -x "$age_bin"
test -d "$transfer" && test ! -L "$transfer"
python3 -I -B - "$transfer" <<'PRIVATE'
import os,stat,sys
s=os.lstat(sys.argv[1])
if not (stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and s.st_mode&0o077==0):raise SystemExit(1)
PRIVATE
test ! -e "$transfer/object.age" && test ! -L "$transfer/object.age"
temp=$(mktemp -d "$transfer/.a02mid-seal.XXXXXXXX")
trap 'rm -rf -- "$temp"' EXIT
# Exact pre-existing bounded owned process-group command; plaintext streams
# directly to current recipient. No plaintext file or public diagnostics.
if ! python3 -I -B ci/a06-owned-cold-native-draft/bound.py 900 bash -c '
  set -euo pipefail
  python3 -I -B ci/a02-midpoint-native-runner-draft/receipt.py pack --result "$1" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" |
    "$2" --encrypt -r "age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg" > "$3"
' bash "$result" "$age_bin" "$temp/object.age" 2>"$temp/seal.log"; then
  printf '%s\n' 'A02MID receipt encryption failed' >&2
  exit 1
fi
python3 -I -B - "$temp/object.age" "$transfer/object.age" <<'PUBLISH'
import os,stat,sys
s=os.lstat(sys.argv[1])
if not (stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_mode&0o077==0 and 0<s.st_size<=4*1024*1024*1024):raise SystemExit(1)
with open(sys.argv[1],'rb') as f:
    if f.read(31)!=b'age-encryption.org/v1\n-> X25519':raise SystemExit(1)
os.link(sys.argv[1],sys.argv[2],follow_symlinks=False)
PUBLISH
rm -rf -- "$temp"
trap - EXIT
