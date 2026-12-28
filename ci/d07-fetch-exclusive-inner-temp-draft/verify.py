#!/usr/bin/env python3
"""Verify immutable dormant D07 inner fetch transformation; no Swift or I/O test."""
import hashlib,importlib.util,sys
from pathlib import Path
repo=Path(sys.argv[1]).resolve();here=Path(__file__).resolve().parent
prior=repo/"ci/d07-hidden-provider-publication-draft/verify.py"
if hashlib.sha256(prior.read_bytes()).hexdigest()!="50dc7b14a5372b7c764ca51fbc28f2e4838e8642064487a1d239a780e063c462":raise ValueError("prior verifier digest")
spec=importlib.util.spec_from_file_location("d07_outer",prior);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(t):return hashlib.sha256(t.encode()).hexdigest()
def read(name):return (here/name).read_text()
pairs=[(read("old1.swift.txt"),read("new1.swift.txt")),(read("old2.swift.txt"),read("new2.swift.txt"))]
def apply(t):
    out=t
    for x,y in pairs:out=m.once(out,x,y)
    for x,y in reversed(pairs):out=m.once(out,y,x)
    need(out==t,"reverse")
    for x,y in pairs:out=m.once(out,x,y)
    i=t.index("    nonisolated private static func fetch")
    z=out.index("    nonisolated private static func fetch")
    need(t[:i]==out[:z],"fetch only")
    end=t.index("\n    }\n}",i)+len("\n    }")
    end2=out.index("\n    }\n}",z)+len("\n    }")
    need(t[end:]==out[end2:],"unchanged suffix")
    return out,t[i:end],out[z:end2]
t=m.base(repo);outer=m.transform(t);need(digest(outer)=="44f935ea42dae7f4076f14d0bed0731ee40c9a457a7d1ef4e33a71ec1603f63d","outer")
combined,old,new=apply(outer)
need(digest(combined)=="b6d69d32cd285a5495214d2c8a9b91e447305f2a2194e2d85d07853e4a94f1a6","combined")
need(digest(old)=="398e3e7acd43774725b15e5e5fb1bc3d4799d781ecb31dd00051e7b34098a504","old fetch")
need(digest(new)=="9fede91ab600c62feb370ba461c5e7aa1c6f4dbce46a65552fa9df9ca9ca5044","new fetch")
independent,*_=apply(t);need(digest(independent)=="7cc2f667f642b4095e56e70f73446a8c406443c570b6bd8a3fe920613b273f73","independent inner")
need(m.once(m.once(independent,m.OLD1,m.NEW1),m.OLD2,m.NEW2)==combined,"commutation")
print("exact nine layers, both compositions, scope and reverse verified; no Swift/filesystem runtime")
