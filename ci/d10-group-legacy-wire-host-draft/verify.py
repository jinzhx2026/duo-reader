"""Verify exact serialized legacy test additions against prior dormant host source."""
from pathlib import Path
import hashlib, subprocess as sp, sys, tempfile
HERE=Path(__file__).resolve().parent
BASE='44dcc66d33dcff9164311e4dbd4db68645d24c0e'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok:raise ValueError('exact legacy wire source mismatch')
def source(repo,path,digest):
    b=sp.check_output(['git','--no-replace-objects','-C',str(repo),'show',BASE+':'+path],timeout=60)
    need(sha(b)==digest);return b
def main(repo):
    before=source(repo,'ci/archive-transaction-followup-draft/ArchivePlanChecks.swift','b8559975e50aaeef4b77e4c3669cfb69560032f6331f06ab968bdfd0582ea557')
    prior=source(repo,'ci/d10-group-identity-draft/HOST_CHECKS.review.diff','5cc129b9913bf2961d293648ecfdd6a3a0e9dac722bad0624775a0db5e1116ec')
    mid='14acdd0c1f1bb71fa1ec30310370af87f501f80b4792aaeef7b43b483682d449'
    post='63f0b0831475e24f578e084f1c994e2ab1a281dfc0064f2b69c168fed786ba1d'
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);f=root/'ArchivePlanChecks.swift';f.write_bytes(before)
        p=root/'first.diff';p.write_bytes(prior);q=HERE/'LEGACY_WIRE_HOST.review.diff'
        for patch,rev,digest in ((p,False,mid),(q,False,post),(q,True,mid),(p,True,sha(before))):
            sp.run(['git','apply',*(['-R'] if rev else []),str(patch)],cwd=root,check=True,capture_output=True,timeout=15)
            need(sha(f.read_bytes())==digest)
    print('D10 LEGACY WIRE HOST SOURCE EXACT APPLY/REVERSE; NO SWIFT OR APP')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(strict=True))
