"""Exact dormant group identity predicates and host test patch; no Swift."""
import hashlib,importlib.util,subprocess as sp,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REF='20bddffb0c16ac467b024e99afc4627a7adc2e8c'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok:raise ValueError('group identity source mismatch')
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def exact(repo,path,digest):
    b=git(repo,'show',REF+':'+path)
    need(sha(b)==digest and (repo/path).read_bytes()==b);return b
def main(repo):
    loader='ci/d10-history-boundary-draft/check.py'
    exact(repo,loader,'00376dc6d82a17d099f10e5c367cffb9d34a3ef180ab55d8cbc82803e0833f50')
    spec=importlib.util.spec_from_file_location('d10_history',repo/loader)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    rev=git(repo,'rev-parse','HEAD').decode().strip()
    _,_,plan,_,_=m.reconstruct(repo,rev)
    fixture=exact(repo,'ci/archive-transaction-followup-draft/ArchivePlanChecks.swift','b8559975e50aaeef4b77e4c3669cfb69560032f6331f06ab968bdfd0582ea557')
    pairs=[
        ('ArchiveRecoveryPlan.swift',plan,'GROUP_IDENTITY.review.diff','e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f','b8d303ffe703e917f9d58e131605a837054ea66ac86b884e83141af6969fc61f'),
        ('ArchivePlanChecks.swift',fixture,'HOST_CHECKS.review.diff','b8559975e50aaeef4b77e4c3669cfb69560032f6331f06ab968bdfd0582ea557','14acdd0c1f1bb71fa1ec30310370af87f501f80b4792aaeef7b43b483682d449')]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        for name,old,patch,pre,post in pairs:
            need(sha(old)==pre)
            f=root/name;f.write_bytes(old)
            p=HERE/patch
            for reverse in (False,True):
                sp.run(['git','apply',*(['-R'] if reverse else []),str(p)],cwd=root,check=True,capture_output=True,timeout=15)
                need(sha(f.read_bytes())==(pre if reverse else post))
    print('D10 GROUP IDENTITY EXACT SOURCE APPLY/REVERSE; NO SWIFT OR APP')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(strict=True))
