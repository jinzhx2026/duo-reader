#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 4
mode=$1; result=$2; age_bin=$3; transfer=$4
case "$mode" in phone|fold) ;; *) exit 2;; esac
case "$result" in pass|fail) ;; *) exit 2;; esac
test -x "$age_bin"
test -d "$transfer" && test ! -L "$transfer"
python3 -I -B - "$transfer" <<'PRIVATE_DIR'
import os,stat,sys
s=os.lstat(sys.argv[1])
if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:raise SystemExit(1)
PRIVATE_DIR
test ! -e "$transfer/object.age" && test ! -L "$transfer/object.age"
# Caller pins the executable and safe 0700 runner-temp transfer directory.
# Create an exclusive scratch path, then publish ciphertext without overwrite.
temp=$(mktemp "$transfer/.a03-object.XXXXXXXX")
log=$(mktemp "$transfer/.a03-seal-log.XXXXXXXX")
trap 'rm -f -- "$temp" "$log"' EXIT
recipient='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
if ! (python3 -I -B ci/a03-geometry-receipt-draft/receipt.py pack --mode "$mode" --result "$result" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" | "$age_bin" --encrypt -r "$recipient" > "$temp") 2>"$log"; then
  printf '%s\n' 'A03 receipt encryption failed' >&2
  exit 1
fi
test -s "$temp"
# Hard link creation refuses an existing destination, then remove temporary link.
python3 -I -B - "$temp" "$transfer/object.age" <<'PUBLISH'
import os,stat,sys
s=os.lstat(sys.argv[1])
if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or not 0<s.st_size<=4*1024*1024*1024:raise SystemExit(1)
with open(sys.argv[1],'rb') as f:
    if f.read(31)!=b"age-encryption.org/v1\n-> X25519":raise SystemExit(1)
os.link(sys.argv[1],sys.argv[2],follow_symlinks=False)
PUBLISH
rm -- "$temp" "$log"
trap - EXIT
