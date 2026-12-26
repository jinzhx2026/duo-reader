#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1 && test "$1" = --combined-hevc
temp=$(mktemp "${TMPDIR:-/tmp}/txt-shared-resume.XXXXXXXX")
trap 'rm -f -- "$temp"' EXIT
python3 -I -B ci/txt-shared-resume-draft/resume.py emit-run > "$temp"
bash "$temp" "$1"
