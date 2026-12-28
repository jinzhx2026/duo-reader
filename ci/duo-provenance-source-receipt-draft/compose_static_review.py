"""Exact source-only compatibility inventory; not a production launcher."""
from pathlib import Path
import time
import source_receipt as r

INPUTS=(
 ("source_receipt.py",12189,"72d3de9686a93fa48cab1547e81c9a84fed77d2cd3347f8045458c9fe3622b09"),
 ("app_artifact_admission.py",4977,"fa07cd346a950142d9f72ec4c2df878a97638a5301137f03019d7391e60378b8"),
 ("codesign_admission.py",4371,"942c053efe2509871b54e56d324cda7946e14b098cf108e96589242f6ba07ae1"),
 ("reviewed/openstep_subset.py",1884,"cc6da0b5b428d1a199b4700b8b5350c35f5f2f70c8878529b03ab16d21e08204"),
 ("reviewed/xcent_relation.py",3323,"caacda5b3c30de6efac5bb23b587ea4fcf18ff1028bd2fe4283aa7978491dade"),
)
BOOT=b'''
import sys, types
def _review_load(n, raw):
    m=types.ModuleType(n)
    sys.modules[n]=m
    exec(compile(raw, "<embedded reviewed source>", "exec"), m.__dict__)
    return m
'''
SMOKE=b'''
if (_PBX.need is need or _REL.observe((),owner="",app_artifact="",complete=False)!="UNBOUND"
        or _PBX.parse(b"{ rootObject = anID; }")!={"rootObject":"anID"}):
    raise RuntimeError("incompatible static source")
print("CAPSULE-IMPORT-ONLY")
'''
def exact_review_transport(root,with_check=False):
    root=Path(root)
    deadline=time.monotonic()+10
    with r.rootfd(root) as fd:
        parts=tuple(r.read_exact(fd,n,z,deadline,h) for n,z,h in INPUTS)
    body=(b"\n".join(parts[:3])+b"\n"+BOOT
          +f"_PBX=_review_load('_duo_review_pbx',{parts[3]!r})\n".encode()
          +f"_REL=_review_load('_duo_review_xcent',{parts[4]!r})\n".encode())
    if with_check:body+=SMOKE
    r.capsule(parts,body)
    return parts,body

if __name__=="__main__":
    parts,body=exact_review_transport(Path(__file__).resolve().parent)
    print("pinned raw source bytes",sum(map(len,parts)),"static capsule bytes",len(body),"dispatchable",False)
