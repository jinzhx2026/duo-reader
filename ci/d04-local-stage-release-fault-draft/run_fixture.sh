#!/bin/bash
# Two independent private roots, actual writer and read-only observer for each cut.
set -euo pipefail
umask 077
test "$#" -eq 2
binary=$1
inputs=$2
run_case() (
    set -euo pipefail
    cut=$1
    case "$cut" in before-sync|before-recheck) ;; *) exit 1;; esac
    root=$(mktemp -d /tmp/duo-record-file.XXXXXX)
    logs=$(mktemp -d /tmp/duo-release-fault-runner.XXXXXX)
    trap 'rm -rf -- "$root" "$logs"' EXIT
    timeout 30s "$binary" writer "$root" "$inputs" "$cut" >"$logs/writer" 2>"$logs/writer.err"
    test ! -s "$logs/writer.err"
    test "$(wc -l < "$logs/writer")" -eq 1
    test "$(wc -c < "$logs/writer")" -le 512
    line=$(cat "$logs/writer")
    uuid='([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})'
    re="^D04_LOCAL_CATALOG_WRITER_HOLD pid=([1-9][0-9]{0,9}) cut=$cut record=([0-9]{1,20}:[0-9]{1,20}) a=([0-9]{1,20}:[0-9]{1,20}) b=([0-9]{1,20}:[0-9]{1,20}) orphan=([0-9]{1,20}:[0-9]{1,20}) checks=16 faults=6 stages=$uuid,$uuid,$uuid,$uuid,$uuid$"
    [[ $line =~ $re ]]
    pid=${BASH_REMATCH[1]}
    record=${BASH_REMATCH[2]}
    a=${BASH_REMATCH[3]}
    b=${BASH_REMATCH[4]}
    orphan=${BASH_REMATCH[5]}
    stages=("${BASH_REMATCH[6]}" "${BASH_REMATCH[7]}" "${BASH_REMATCH[8]}" "${BASH_REMATCH[9]}" "${BASH_REMATCH[10]}")
    test "$record" != "$a" && test "$record" != "$b" && test "$record" != "$orphan"
    test "$a" != "$b" && test "$a" != "$orphan" && test "$b" != "$orphan"
    timeout 30s "$binary" reader "$root" "$inputs" "$cut" "$pid" "$record" "$a" "$b" "$orphan" "${stages[@]}" >"$logs/reader" 2>"$logs/reader.err"
    test ! -s "$logs/reader.err"
    test "$(wc -l < "$logs/reader")" -eq 1
    test "$(wc -c < "$logs/reader")" -le 512
    line=$(cat "$logs/reader")
    re="^D04_LOCAL_CATALOG_READER_HOLD pid=([1-9][0-9]{0,9}) cut=$cut generation=9 originals=2 orphan=1 release_absent=1 held=4 owner_refused=1$"
    [[ $line =~ $re ]]
    test "${BASH_REMATCH[1]}" != "$pid"
    printf 'D04 LOCAL STAGE RELEASE CUT %s ACTUAL_UNCERTAIN FRESH_HOLD OK\n' "$cut"
)
run_case before-sync
run_case before-recheck
printf 'D04 LOCAL STAGE RELEASE FAULTS SYNTHETIC OK 2 CUTS 12 CHECKS 2 FRESH OBSERVERS\n'
