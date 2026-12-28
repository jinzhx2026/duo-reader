"""Exact one-test-path B12 evidence hardening source-only; no UIKit or IME."""
import hashlib,subprocess as sp,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='47e6c9010b28607cfbc0658c33bac1b8da0b9458';TREE='8b64b4bc60b147d002b0b46ea5b827fd836a0201';PATH='DuoReaderUITests/DraftTests.swift'
PRE='1cf6c74e75ccb4e5b29f9e1067d21356445f10f75c4655c52f866216dba4334c';POST='75d35cbf5f4631825acbdc8355cab184825335a4a67f0803f8b953b25c9d11cc'
PATCH='65585947c057557e54bf732940bf1854b78d0d9836e943b3d8f7c70e3614b9dc';HELPER='e81b9fb61d1f7ec026e7833790827202160b368505041fbaa1eb3c36fc252998'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=45)
def transform(raw,patch,helper):
 need(sha(raw)==PRE and sha(patch)==PATCH and sha(helper)==HELPER,'exact input')
 with tempfile.TemporaryDirectory() as td:
  root=Path(td);p=root/PATH;p.parent.mkdir();p.write_bytes(raw);pf=root/'patch';pf.write_bytes(patch)
  rows=git(root,'apply','--numstat','-z',str(pf)).rstrip(b'\0').split(b'\0')
  need(len(rows)==1 and rows[0].split(b'\t',2)[2]==PATH.encode(),'exact single test path')
  git(root,'apply','--check','--whitespace=error',str(pf));git(root,'apply','--whitespace=error',str(pf));after=p.read_bytes()
  need(sha(after)==POST and after.count(helper)==1,'exact postimage and embedded pure helper')
  git(root,'apply','--reverse','--check',str(pf));git(root,'apply','--reverse',str(pf));need(p.read_bytes()==raw,'exact reverse')
 return after
def verify(repo,ref=BASE):
 need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==TREE,'exact anchor tree');git(repo,'merge-base','--is-ancestor',BASE,ref)
 raw=git(repo,'show',BASE+':'+PATH);need(raw==git(repo,'show',ref+':'+PATH),'exact old test source')
 return transform(raw,(HERE/'draft-selection.patch').read_bytes(),(HERE/'DraftSelectionEvidence.swift').read_bytes())
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--ref',default=BASE);x=p.parse_args();print('B12_DRAFT_SELECTION_SOURCE_ONLY_OK',sha(verify(x.repo.resolve(),x.ref)))
