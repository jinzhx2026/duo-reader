#!/usr/bin/env python3
"""Run fixed source gate plus eight offline negative controls."""
import hashlib
import sys
from pathlib import Path
from verify import check, parse, apply

if len(sys.argv) != 4:
    raise SystemExit("usage: test.py STOCK TERMINAL_PATCH C_PATCH")
s,t,c = (Path(p).read_bytes() for p in sys.argv[1:])
combined = check(s,t,c)
assert hashlib.sha256(combined).hexdigest() == 'cd61cdffcae76065bbfac78d4a3ce2375dfc48fb39ca0b885b8667cd5b751118'
print("PASS positive exact composition, both orders and inverse")
def rejected(fn, name):
    try:
        fn()
    except ValueError:
        print("PASS reject", name)
    else:
        raise AssertionError(name)

rejected(lambda:check(s+b'\n',t,c),'stock mutation')
rejected(lambda:check(s,t+b'\n',c),'terminal patch mutation')
rejected(lambda:check(s,t,c+b'\n'),'C patch mutation')
rejected(lambda:check(combined,t,c),'combined as stock')
rejected(lambda:parse(t,b'wrong.swift'),'wrong path')
rejected(lambda:parse(t.replace(b'@@ -19,6',b'@@ -19,7',1),b'DuoReader/ReadingLamp.swift'),'hunk count')
rejected(lambda:apply(b'foo\nfoo\n',[(b'foo\n',b'bar\n')]),'ambiguous old context')
rejected(lambda:apply(b'xfoo\n',[(b'foo\n',b'bar\n')]),'non-line-boundary context')
