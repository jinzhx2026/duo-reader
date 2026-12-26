"""Distinct A07 progress receipt, reusing only reviewed streaming container."""
import argparse,hashlib,importlib.util,os,subprocess as sp,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
A03=ROOT/"ci/a03-geometry-receipt-draft/receipt.py"
A03_SHA="9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2"
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def envelope():
    if A03.is_symlink() or hashlib.sha256(A03.read_bytes()).hexdigest()!=A03_SHA:raise RuntimeError("reviewed receipt container drift")
    base=load("a07_container",A03);a=load("a07_capture",Path(__file__).with_name("a07.py"))
    # Reuse only generic TAR/ZIP/age/private inventory implementation;
    # version, actual case, source identity, clips and native binding are A07.
    base.VERSION="A07-PROGRESS-2";base.EXPERIMENT=a.EXPERIMENT;base.GENERATED=a.GENERATED
    base.CASES={"phone":a.CASE};base.CLIPS=a.CLIPS
    base.LIMITS={**{n+".mp4":1024*base.MIB for n in a.CLIPS},**{n:v for n,v in base.LIMITS.items() if not n.endswith(".mp4")}}
    base.ALLOWED=set(base.LIMITS)
    base.native_binding=lambda proof,mode:a.binding(ROOT,proof,True)
    return base
if __name__=="__main__":
    sys.exit(envelope().main())
