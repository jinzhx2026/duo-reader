#!/usr/bin/env python3
"""Exact dormant A02 PaperTools source transform; no Swift/UI."""
from pathlib import Path
import hashlib, re, subprocess, sys, tempfile
repo=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent
P="DuoReader/PaperTools.swift"
def check(ok,msg):
    if not ok:raise ValueError(msg)
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
def read(path,blob):
    b=(repo/path).read_bytes()
    check(hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==blob,"source "+path)
    return b.decode()
def replace(t,old,new):
    check(t.count(old)==1,"unique anchor")
    return t.replace(old,new,1)
def patch(t,r):
    prefix="--- a/"+P+"\n+++ b/"+P+"\n"
    check(r.count(prefix)==1,"exact target")
    body=r.split(prefix)[1].split("\ndiff --git ")[0]
    hunks=re.split(r"^@@ [^\n]+\n",body,flags=re.M)[1:]
    check(hunks,"patch hunks")
    for h in hunks:
        x="".join(l[1:] for l in h.splitlines(True) if l[:1] in (" ","-"))
        y="".join(l[1:] for l in h.splitlines(True) if l[:1] in (" ","+"))
        t=replace(t,x,y)
    return t
formal=read(P,"8d920d00e8ccca1df23e57a51331de2dfbea9375")
check(sha(formal)=="79737c3d5dfd7ddfd2a55df60b03a623c92065846308f0e914cb571fd66e258b","formal")
a=patch(formal,read("ci/a03-minimal-formal-integration-draft/a03-minimal-five-path.patch","25bed80a5aababce0d01e3580b5adb8b88732667"))
check(sha(a)=="c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed","A03")
old=patch(a,read("ci/a02-first-hint-persistence-draft/a02-first-hint-after36.patch","87aabced62f403b64d2403a4dda55f956953180a"))
check(sha(old)=="eda15c4ff424950f7c1de4e32a7ba389d2ca416d7fafac31af51864be0be18a0","A02")
before='    @Environment(\\.accessibilityReduceMotion) private var reduced\n'
after='    @Environment(\\.accessibilityReduceMotion) private var deviceReduced\n    @AppStorage("desk.quiet") private var quietDesk = false\n    private var reduced: Bool { deviceReduced || quietDesk }\n'
post=replace(old,before,after)
check(sha(post)=="641180c11e0f02a98aa9971a50ac0821d4050947f679bd1790316bc99d25b60a","new")
check(replace(post,after,before)==old,"inverse")
for path in ("DuoReader/ReaderScreen.swift","DuoReader/LibraryView.swift"):
    s=(repo/path).read_text()
    check('@AppStorage("desk.quiet")' in s and "deviceReduced || quietDesk" in s,"other motion gate "+path)
with tempfile.TemporaryDirectory(prefix="a02-hint-") as tmp:
    t=Path(tmp);(t/"old").write_text(old);(t/"post").write_text(post)
    subprocess.run(["node",str(here/"model.js"),str(t/"old"),str(t/"post")],check=True,timeout=10)
print("Exact layers, inverse and source matrix verified; no Swift/SwiftUI")
