#!/usr/bin/env python3
"""Dormant exact D09 bridge check, applies only to disposable public source."""
import hashlib,pathlib,re,subprocess,sys,tempfile
repo=pathlib.Path(sys.argv[1]).resolve();here=pathlib.Path(__file__).resolve().parent
REF="f33efebafe82734fbd6ce8093e6965c35d211a7c"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pinned_git(path,digest):
    b=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",REF+":"+path],timeout=30)
    need(sha(b)==digest,"exact "+path);return b
def pinned_here(path,digest):
    b=(here/path).read_bytes();need(sha(b)==digest,"candidate "+path);return b
formal=pinned_git("DuoReader/PersonalShelf.swift","baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89")
owner=pinned_git("ci/d09-actual-picker-wiring-review/D09_PICKER_WIRING.review.diff","a7e478ab13f0a13040d628a177f97925ca2b8968798fdc25640b5c896f891d4e")
pinned_git("ci/d09-controller-binding-review/ControllerBinding.swift","0696bc696f06d9815ed02f561896b5afff08260f4418da5e00f8a90facff31c9")
bridge=pinned_here("PICKER_OUTCOME_BRIDGE.review.diff","3eaa9da21cc8f31338228de01dc5a55618ab629997a170a81c996ff702ac6917")
pinned_here("D09ControllerOutcomeJournal.swift","22cdc5d2a23fe29b37afc3567b00e75ac74d2f5c1f2ac01cf4eb739359fe41c9")
pinned_here("main.swift","9db366c3484ea30c0814076fbc7b3771d6c7f64b98c3a807e652b5792fc0e03f")
for p in (owner,bridge):
    need(p.startswith(b"--- a/PersonalShelf.swift\n+++ b/PersonalShelf.swift\n") and p.count(b"\n--- a/")==0,"one exact patch path")
def resolve(x):
    i=x.index(b"        private func resolve(")
    e=x.index(b"\n        }",i)+len(b"\n        }")
    return x[i:e]
with tempfile.TemporaryDirectory(prefix="d09-bridge-") as tmp:
    t=pathlib.Path(tmp);s=t/"PersonalShelf.swift";s.write_bytes(formal)
    def apply(payload,reverse=False):
        p=t/"candidate.patch";p.write_bytes(payload)
        args=["git","apply","--whitespace=error"]+(["--reverse"] if reverse else [])
        subprocess.run(args+["--check",str(p)],cwd=t,check=True,timeout=20)
        subprocess.run(args+[str(p)],cwd=t,check=True,timeout=20)
    apply(owner);mid=s.read_bytes();need(sha(mid)=="0f9c0760c49954bd903a12783a60c6a80c1ecc097cf23e9566c02fcb4f938137","owner post")
    apply(bridge);post=s.read_bytes();need(sha(post)=="e3d64eba747333ebdd94c89485efce2506673ae6b7b82cf60ecce56d08650681","bridge post")
    need(resolve(post)==resolve(formal),"formal resolve unchanged")
    need(post.split(b"struct PersonalShelfView: View",1)[1]==formal.split(b"struct PersonalShelfView: View",1)[1],"unchanged shelf downstream")
    for call in (b"resolve(nil)",b"resolve(urls)"):
        need(post.count(b"#endif\n            "+call)==1,"unconditional native forwarding")
    apply(bridge,True);need(s.read_bytes()==mid,"bridge reverse")
    apply(owner,True);need(s.read_bytes()==formal,"owner reverse")
print("D09 exact two patches and reverse, unchanged native forwarding; NO SWIFT, APP, HOST AUTHORITY")
