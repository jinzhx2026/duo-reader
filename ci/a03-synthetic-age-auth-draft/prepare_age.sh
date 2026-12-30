#!/bin/bash
# Dormant, explicit separately reviewed fixture-only host preparation.
# No installations, sudo, scripts, existing key material or provider operations.
set -euo pipefail
umask 077
test "$(id -u)" -ne 0
test "$(uname -s)" = Linux
test "$(uname -m)" = x86_64
test "$#" = 1
root="$1"
[[ "$root" =~ ^/tmp/[a-zA-Z0-9._-]+$ ]]
test -d "$root" && test ! -L "$root"
test "$(stat -c %u "$root")" = "$(id -u)"
test "$(stat -c %a "$root")" = 700
test -z "$(ls -A "$root")"
keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg
test -f "$keyring" && test ! -L "$keyring"
test "$(stat -c %u "$keyring")" = 0
mode="$(stat -c %a "$keyring")"
[[ "$mode" =~ ^[0-7]{3,4}$ ]]
(( (8#$mode & 0022) == 0 ))
mkdir -m 700 "$root/lists" "$root/cache" "$root/sourceparts" "$root/confparts" "$root/prefix" "$root/down"
mkdir -m 700 "$root/lists/partial" "$root/cache/archives" "$root/cache/archives/partial"
: > "$root/status"
cat > "$root/source.list" <<'EOF'
deb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://security.ubuntu.com/ubuntu noble-security universe
EOF
cat > "$root/apt.conf" <<EOF
Dir::Etc::main "/dev/null";
Dir::Etc::parts "$root/confparts";
Dir::Etc::sourcelist "$root/source.list";
Dir::Etc::sourceparts "$root/sourceparts";
Dir::State::status "$root/status";
Dir::State::lists "$root/lists";
Dir::Cache "$root/cache";
APT::Architecture "amd64";
APT::Architectures { "amd64"; };
APT::Get::AllowUnauthenticated "false";
Acquire::AllowInsecureRepositories "false";
Acquire::AllowDowngradeToInsecureRepositories "false";
Acquire::Check-Valid-Until "true";
Acquire::Check-Date "true";
Acquire::Languages "none";
Acquire::Retries "0";
Acquire::https::Verify-Peer "true";
Acquire::https::Verify-Host "true";
EOF
# APT authenticates signed release and index via preinstalled Ubuntu keyring.
# Fail closed on any partial/update warning (error mode is mandatory).
export APT_CONFIG="$root/apt.conf"
timeout 150s /usr/bin/apt-get -o APT::Update::Error-Mode=any update > "$root/index.log" 2>&1
version='1.1.1-1ubuntu0.24.04.3'
digest='22ed034e16d8a7662d94dbb8d9f644f01284c6d87bc6b619903e38ba91125337'
package="age_${version}_amd64.deb"
timeout 10s /usr/bin/apt-cache show "age:amd64=$version" > "$root/index.record" 2>&1
# Require a unique matching authenticated index stanza and exact independent pin.
python3 -I -B - "$root/index.record" <<'PY'
import sys
from pathlib import Path
raw=Path(sys.argv[1]).read_text(encoding="utf-8")
rows=[]
for stanza in raw.strip().split("\n\n"):
    fields={}
    for line in stanza.splitlines():
        if line.startswith((" ","\t")): continue
        k,sep,v=line.partition(": ")
        if not sep or k in fields: raise SystemExit(2)
        fields[k]=v
    rows.append(fields)
expected={"Package":"age","Version":"1.1.1-1ubuntu0.24.04.3","Architecture":"amd64",
          "Filename":"pool/universe/a/age/age_1.1.1-1ubuntu0.24.04.3_amd64.deb",
          "Size":"1629868","SHA256":"22ed034e16d8a7662d94dbb8d9f644f01284c6d87bc6b619903e38ba91125337"}
if len(rows)!=1 or any(rows[0].get(k)!=v for k,v in expected.items()): raise SystemExit(3)
PY
(
  cd "$root/down"
  timeout 60s /usr/bin/apt-get download "age:amd64=$version" > "$root/download.log" 2>&1
  test -f "$package" && test ! -L "$package"
  test "$(stat -c %s "$package")" = 1629868
  test "$(sha256sum "$package" | cut -d' ' -f1)" = "$digest"
  test "$(dpkg-deb -f "$package" Package)" = age
  test "$(dpkg-deb -f "$package" Version)" = "$version"
  test "$(dpkg-deb -f "$package" Architecture)" = amd64
  # Extract only; never dpkg -i or execute maintainer scripts.
  timeout 20s /usr/bin/dpkg-deb -x "$package" "$root/prefix"
)
for binary in age age-keygen; do
  exe="$root/prefix/usr/bin/$binary"
  test -f "$exe" && test ! -L "$exe" && test -x "$exe"
  test "$(stat -c %u "$exe")" = "$(id -u)"
  /usr/bin/readelf -h "$exe" | grep -Eq 'Machine:.*Advanced Micro Devices X86-64'
done
actual="$(env -i PATH=/usr/bin:/bin HOME="$root" LC_ALL=C timeout 5s "$root/prefix/usr/bin/age" --version)"
test "$actual" = 1.1.1 || test "$actual" = v1.1.1
printf 'A03_AGE_PACKAGE_PIN_OK ubuntu=noble-security arch=amd64 package=1.1.1-1ubuntu0.24.04.3\n'
