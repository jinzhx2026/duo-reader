#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1 && test "$1" = --combined-hevc
temp=$(mktemp "${TMPDIR:-/tmp}/txt-passage-root.XXXXXXXX")
trap 'rm -f -- "$temp"' EXIT
python3 -I -B ci/txt-passage-root-draft/root_ready.py emit-run > "$temp"
bash "$temp" "$1"
