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
re='^D04_LOCAL_CATALOG_WRITER_OK pid=([1-9][0-9]{0,9}) record=([0-9]{1,20}:[0-9]{1,20}) a=([0-9]{1,20}:[0-9]{1,20}) b=([0-9]{1,20}:[0-9]{1,20}) orphan=([0-9]{1,20}:[0-9]{1,20}) checks=16$'
[[ $line =~ $re ]]
pid=${BASH_REMATCH[1]}
record=${BASH_REMATCH[2]}
a=${BASH_REMATCH[3]}
b=${BASH_REMATCH[4]}
orphan=${BASH_REMATCH[5]}
test "$record" != "$a" && test "$record" != "$b" && test "$record" != "$orphan"
test "$a" != "$b" && test "$a" != "$orphan" && test "$b" != "$orphan"
timeout 30s "$binary" reader "$root" "$inputs" "$pid" "$record" "$a" "$b" "$orphan" >"$logs/reader" 2>"$logs/reader.err"
test ! -s "$logs/reader.err"
test "$(wc -l < "$logs/reader")" -eq 1
test "$(wc -c < "$logs/reader")" -le 512
line=$(cat "$logs/reader")
re='^D04_LOCAL_CATALOG_READER_OK pid=([1-9][0-9]{0,9}) generation=9 originals=2 orphan=1$'
[[ $line =~ $re ]]
test "${BASH_REMATCH[1]}" != "$pid"
printf 'D04 LOCAL CATALOG JOIN SYNTHETIC OK 16 FRESH_READER_OK\n'
