#!/bin/bash
# Two real independent processes, one private cooperating synthetic root.
set -euo pipefail
umask 077
test "$#" -eq 2
binary=$1
inputs=$2
root=$(mktemp -d /tmp/duo-record-file.XXXXXX)
logs=$(mktemp -d /tmp/duo-catalog-runner.XXXXXX)
trap 'rm -rf -- "$root" "$logs"' EXIT
timeout 30s "$binary" writer "$root" "$inputs" >"$logs/writer" 2>"$logs/writer.err"
test ! -s "$logs/writer.err"
test "$(wc -l < "$logs/writer")" -eq 1
test "$(wc -c < "$logs/writer")" -le 512
line=$(cat "$logs/writer")
uuid='([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})'
re="^D04_LOCAL_CATALOG_WRITER_OK pid=([1-9][0-9]{0,9}) record=([0-9]{1,20}:[0-9]{1,20}) a=([0-9]{1,20}:[0-9]{1,20}) b=([0-9]{1,20}:[0-9]{1,20}) orphan=([0-9]{1,20}:[0-9]{1,20}) checks=16 releases=12 stages=$uuid,$uuid,$uuid,$uuid,$uuid$"
[[ $line =~ $re ]]
pid=${BASH_REMATCH[1]}
record=${BASH_REMATCH[2]}
a=${BASH_REMATCH[3]}
b=${BASH_REMATCH[4]}
orphan=${BASH_REMATCH[5]}
stages=("${BASH_REMATCH[6]}" "${BASH_REMATCH[7]}" "${BASH_REMATCH[8]}" "${BASH_REMATCH[9]}" "${BASH_REMATCH[10]}")
test "$record" != "$a" && test "$record" != "$b" && test "$record" != "$orphan"
test "$a" != "$b" && test "$a" != "$orphan" && test "$b" != "$orphan"
timeout 30s "$binary" reader "$root" "$inputs" "$pid" "$record" "$a" "$b" "$orphan" "${stages[@]}" >"$logs/reader" 2>"$logs/reader.err"
test ! -s "$logs/reader.err"
test "$(wc -l < "$logs/reader")" -eq 1
test "$(wc -c < "$logs/reader")" -le 512
line=$(cat "$logs/reader")
re='^D04_LOCAL_CATALOG_READER_OK pid=([1-9][0-9]{0,9}) generation=9 originals=2 orphan=1 release_absent=1 held=5$'
[[ $line =~ $re ]]
test "${BASH_REMATCH[1]}" != "$pid"
printf 'D04 LOCAL CATALOG STAGE RELEASE SYNTHETIC OK 16+12 FRESH_OBSERVER_OK\n'
