#!/usr/bin/env python3
"""Exact isolated preview/live auto-flow candidate; only source and state models."""
import hashlib
import json
import pathlib
import sys

spec=json.loads((pathlib.Path(__file__).resolve().parent/"recipe.json").read_bytes())
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def check(ok,label):
    if not ok: raise ValueError(label)
    print("PASS",label)
def apply(raw,changes):
    for a,b in changes:
        a,b=a.encode(),b.encode()
        if raw.count(a)!=1: raise ValueError("nonunique anchor")
        raw=raw.replace(a,b,1)
    return raw
if len(sys.argv)!=2:
    raise SystemExit("usage: verify.py REPO_ROOT")
root=pathlib.Path(sys.argv[1])
files={}
for p,v in spec["sources"].items():
    data=(root/p).read_bytes()
    check(blob(data)==v["stock"],"stock "+p)
    post=apply(data,v["replacements"])
    check(blob(post)==v["post"],"post "+p)
    check(apply(post,[(b,a) for a,b in reversed(v["replacements"])])==data,"reverse "+p)
    check(post.count(b'if configured > 0 { saved.flowPoints = configured }')==data.count(b'if configured > 0 { saved.flowPoints = configured }')==1,"configured precedence "+p)
    files[p]=data.decode()
for p,h in spec["fixtures"].items():
    data=(root/p).read_bytes()
    check(blob(data)==h,"fixture "+p)
    files[p]=data.decode()
reader=files["DuoReader/ReaderScreen.swift"]
shelf=files["DuoReader/ShelfView.swift"]
continuous=files["DuoReader/ContinuousReader.swift"]
settings=files["DuoReader/LampSettings.swift"]
record=files["DuoReader/ReadingRecord.swift"]
check('@AppStorage("desk.points") private var points = 20' in reader and
      'if enabled && record.flowPoints == nil { record.flowPoints = points }' in reader and
      'if record.flowPoints == nil { record.flowPoints = Int(fontSize) }' in reader,"manual flow seeds ordinary points")
check('let points = min(28, max(16, record.flowPoints ?? 20))' in continuous and
      'flow-settings' in continuous and 'flowCache.resolve' in shelf,"actual renderer and preview use flow metrics")
check('@AppStorage("desk.flowPoints") private var flowPoints = 0' in settings and
      'existingPoints ?? points' in settings and 'points = min(24, points + 2)' in settings,"settings display fallback vs ordinary 24")
check('var flowPoints: Int?' in record and 'else { return Self() }' in record and 'var continuous: Bool?' in record,"fresh record has nil flow state")
check('args.contains("-reader")' in reader and 'args.contains("-openingLab") && !args.contains("-flowTest")' in shelf,"diagnostic path anchors")

# Pure model of initializer branch decisions, not UserDefaults or SwiftUI.
def state(kind, *, ordinary=24,configured=0,flow=None,mode=None,unopened=True,enabled=True,
          snapshot=False,owned=False,destination="none",openinglab=False,flowtest=False,fixed=True):
    auto=(not snapshot if kind=="reader" else not owned) and unopened and mode is None and enabled
    if auto: mode=True
    if configured is not None and configured>0: flow=configured
    if destination=="valid": mode=None
    if fixed and auto and mode is True and flow is None and (kind=="reader" or not snapshot):
        flow=20 if ordinary is None else ordinary
    if kind=="preview" and openinglab and not flowtest:
        mode,flow=None,None
    return mode,flow

# expected reader/live and preview states; ordinary cases should agree.
cases=[
 ("missing flow config",dict(configured=None),(True,24),(True,24)),
 ("explicit zero",dict(configured=0),(True,24),(True,24)),
 ("missing ordinary points",dict(ordinary=None),(True,20),(True,20)),
 ("positive override",dict(configured=26),(True,26),(True,26)),
 ("existing per-book",dict(flow=22),(True,22),(True,22)),
 ("override outranks stored",dict(configured=26,flow=22),(True,26),(True,26)),
 ("already visited",dict(unopened=False),(None,None),(None,None)),
 ("auto disabled",dict(enabled=False),(None,None),(None,None)),
 ("explicit fixed mode",dict(mode=False),(False,None),(False,None)),
 ("preexisting continuous mode",dict(mode=True),(True,None),(True,None)),
 ("same-book valid destination",dict(destination="valid"),(None,None),(None,None)),
 ("destination existing explicit override",dict(destination="valid",configured=26),(None,26),(None,26)),
 ("invalid destination",dict(destination="invalid"),(True,24),(True,24)),
 ("snapshot flow test",dict(snapshot=True,flowtest=True),(None,None),(True,None)),
 ("snapshot positive configured",dict(snapshot=True,flowtest=True,configured=26),(None,26),(True,26)),
 ("owned preview",dict(owned=True),(True,24),(None,None)),
 ("openingLab resets preview",dict(snapshot=True,openinglab=True),(None,None),(None,None)),
]
for name,kw,live,preview in cases:
    check(state("reader",**kw)==live,"reader "+name)
    check(state("preview",**kw)==preview,"preview "+name)
check(state("reader",fixed=False)==(True,None)==state("preview",fixed=False),"stock auto nil falls back 20")
check(state("reader")==state("preview")== (True,24),"candidate auto both paths seed 24")
print("PASS exact sources and 34 scenario checks, plus stock/candidate controls; no Swift or UI")
