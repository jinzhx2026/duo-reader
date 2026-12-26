#!/bin/bash
# Public runner may transfer only ciphertext. Enclosing workflow must pin age binary hash.
set +x
set -euo pipefail
umask 077
exec 3>&1
exec >/dev/null 2>&1
here="$(cd "$(dirname "$0")" && pwd)"
[[ "$#" = 4 ]]
age="$1"; target="$2"; run="$3"; commit="$4"
[[ "$age" = /* && -f "$age" && ! -L "$age" && -x "$age" && "$("$age" --version)" = v1.3.1 ]]
[[ "$target" = /* && "$target" = *.age && ! -e "$target" && ! -L "$target" ]]
[[ "$run" =~ ^[0-9]{1,20}$ && "$commit" =~ ^[0-9a-f]{40}$ ]]
[[ "$(git rev-parse HEAD)" = "$commit" && -z "$(git status --porcelain)" && ! -e docx-provenance-proof && ! -L docx-provenance-proof ]]
python3 -B - "$target" <<'GUARDS'
import os,sys,tempfile
from pathlib import Path
root=Path.cwd().resolve()
target=Path(sys.argv[1])
allowed=[Path(tempfile.gettempdir()).resolve(),Path(os.environ.get("RUNNER_TEMP",tempfile.gettempdir())).resolve()]
assert os.environ.get("DOCX_PROVENANCE_DISPOSABLE_ROOT")==str(root)
assert any(root.is_relative_to(p) and root!=p for p in allowed)
assert target.parent.is_dir() and target.parent.resolve()==target.parent
assert any(target.is_relative_to(p) and target!=p for p in allowed)
assert not target.is_relative_to(root)
GUARDS
# Current verified v3 public recipient; historical recipient intentionally retired.
recipient=age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg
target_tmp="$target.partial"
[[ ! -e "$target_tmp" && ! -L "$target_tmp" ]]
log="$(mktemp "${TMPDIR:-/tmp}/docx-provenance-log.XXXXXXXX")"
trap 'rm -f -- "$log" "$target_tmp"' EXIT
result=pass
bash "$here/run.sh" > "$log" 2>&1 || result=fail
mkdir -p -m 700 docx-provenance-proof
[[ -d docx-provenance-proof && ! -L docx-provenance-proof && ! -e docx-provenance-proof/run.log ]]
mv "$log" docx-provenance-proof/run.log
if [[ "$result" = pass ]]; then python3 -B "$here/receipt.py" validate || result=fail; fi
python3 -B "$here/receipt.py" seal "$result" "$run" "$commit" | "$age" --encrypt --recipient "$recipient" -o "$target_tmp"
[[ -s "$target_tmp" && -f "$target_tmp" && ! -L "$target_tmp" && ! -e "$target" && ! -L "$target" ]]
python3 -B - "$target_tmp" <<'CIPHER'
import pathlib,sys
with pathlib.Path(sys.argv[1]).open("rb") as f:
    assert f.read(31)==b"age-encryption.org/v1\n-> X25519"
CIPHER
mv -n "$target_tmp" "$target"
[[ ! -e "$target_tmp" && -s "$target" && -f "$target" && ! -L "$target" ]]
printf 'SEALED %s\n' "$(shasum -a 256 "$target" | cut -d' ' -f1)" >&3
printf 'DOCX_PROVENANCE_NATIVE_%s\n' "$result" >&3
[[ "$result" = pass ]]
