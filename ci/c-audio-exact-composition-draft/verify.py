#!/usr/bin/env python3
"""Read-only exact two-patch composition. No writes, compilation or dispatch."""
import hashlib
import re
import sys
from pathlib import Path

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()

def bound(raw, wanted, label):
    require(blob(raw) == wanted, label + ': Git blob mismatch')
    return raw

def digest(raw, wanted, label):
    require(hashlib.sha256(raw).hexdigest() == wanted, label + ': SHA256 mismatch')

def parse(raw, pathname):
    lines = raw.splitlines(keepends=True)
    require(len(lines) >= 3 and lines[:2] == [b'--- a/'+pathname+b'\n', b'+++ b/'+pathname+b'\n'], 'patch paths')
    require(all(x.endswith(b'\n') for x in lines), 'LF termination')
    hunks = []
    i = 2
    while i < len(lines):
        m = re.fullmatch(rb'@@ -(\d+),(\d+) \+(\d+),(\d+) @@\n', lines[i])
        require(m is not None, 'invalid hunk header')
        a, an, b, bn = map(int, m.groups())
        require(a > 0 and b > 0 and an > 0 and bn > 0, 'invalid hunk span')
        i += 1
        old, new = [], []
        changed = False
        while i < len(lines) and not lines[i].startswith(b'@@'):
            line = lines[i]
            require(line[:1] in (b' ', b'-', b'+'), 'invalid hunk data')
            if line[:1] != b'+': old.append(line[1:])
            if line[:1] != b'-': new.append(line[1:])
            changed |= line[:1] != b' '
            i += 1
        require(len(old) == an and len(new) == bn and changed, 'hunk count mismatch')
        hunks.append((b''.join(old), b''.join(new)))
    require(len(hunks) == 2, 'exactly two hunks required')
    return hunks

def apply(raw, hunks, reverse=False):
    for old, new in (reversed(hunks) if reverse else hunks):
        if reverse: old, new = new, old
        at = raw.find(old)
        require(at >= 0 and raw.find(old, at+1) < 0, 'non-unique exact context')
        require(at == 0 or raw[at-1:at] == b'\n', 'context not at line boundary')
        raw = raw[:at] + new + raw[at+len(old):]
    return raw

def check(stock, term_patch, c_patch):
    stock = bound(stock, '015de513341eae3f961145cc8839bcb8fd7eee27', 'stock')
    digest(stock, '7fd40985ed3d7077ba3e5e516c9c8b04387c734344ec81cf644471e23bd7add0', 'stock')
    term_patch = bound(term_patch, 'c19ad6abe5f4fe5835829da9a5f51abc8bfc4ea1', 'terminal patch')
    c_patch = bound(c_patch, '91cc31ead5c35112ff148bce2fb0d171fc860fe0', 'C patch')
    t = parse(term_patch, b'DuoReader/ReadingLamp.swift')
    c = parse(c_patch, b'ReadingLamp.swift')
    terminal = bound(apply(stock,t), 'f2f7cf573683c4b2e8d59d1550ad57a1aaa3967a', 'terminal')
    digest(terminal, 'bb116e6074ee6ca3bddb6b53118e094681f57915a319ec3900bbb369c0dd7d6e', 'terminal')
    combined = bound(apply(terminal,c), 'b11ba06af2889f77d7fbf615f51b77cbd6731497', 'experiment combined')
    require(apply(combined,c,True) == terminal, 'reverse C mismatch')
    require(apply(terminal,t,True) == stock, 'reverse terminal mismatch')
    c_only = apply(stock,c)
    digest(c_only, '367c6bba4a10b1ffc85a00bb0a7cec640ac2d3bdbe683948528e55facecdae82', 'C-only')
    require(apply(c_only,t) == combined, 'C-first combination mismatch')
    require(apply(combined,t,True) == c_only, 'reverse other terminal mismatch')
    require(apply(c_only,c,True) == stock, 'reverse other C mismatch')
    return combined

if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('usage: verify.py STOCK TERMINAL_PATCH C_PATCH')
    combined = check(*(Path(p).read_bytes() for p in sys.argv[1:]))
    print('PASS exact stock, terminal, C-only and experiment-combined byte identity; both orders and reversals')
    print('combined SHA256', hashlib.sha256(combined).hexdigest())
