#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1 && test "$1" = --combined-hevc
temp=$(mktemp "${TMPDIR:-/tmp}/txt-note-modal.XXXXXXXX")
trap 'rm -f -- "$temp"' EXIT
python3 -I -B ci/txt-note-modal-draft/modal_note.py emit-run > "$temp"
bash "$temp" "$1"
