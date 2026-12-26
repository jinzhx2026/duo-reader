#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 2
case "$1" in share|open) ;; *) exit 2;; esac
case "$2" in txt|epub|pdf|docx) ;; *) exit 2;; esac
temp=$(mktemp "${TMPDIR:-/tmp}/share-format-matrix.XXXXXXXX")
trap 'rm -f -- "$temp"' EXIT
python3 -I -B ci/share-format-matrix/matrix.py emit-run "$2" > "$temp"
bash "$temp" "$1"
