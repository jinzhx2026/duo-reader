"""Exact previously compiled final30 product, one new normal UI XCTest only."""
import hashlib,importlib.util,io,json,subprocess as sp,tarfile
from pathlib import Path
CASE='DuoReaderUITests/LocalInsightConsentUITests/testNormalConsentRevocationWithoutInference'
BASE='f3452710e0748055f2738935a79a9ad3752800af'
PRIOR='ci/d07-directory-entry-followup/run.py';PRIOR_SHA='a469bc7507ab4dc1b822cc4221fb40d6bee85beeb170b888495e7ea47c1a734e'
MATRIX='ci/third-batch-compile-draft/manifest.json';MATRIX_SHA='7059eae7e50dea7c28e97b8bd66964944c107fbfe5081a66b857db7e0eb2597e'
TEST='DuoReaderUITests/LocalInsightConsentUITests.swift';TEST_SHA='777537193e734a6221d7c217500252681d818d7cf89f18b6527a1fe770bf2dc5'
TREES={'DuoReader':'8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77','DuoReaderUITests':'94ea71ebeeb7c80da0c5053796b2222889d59a48','Config':'31635d163fc451855eac1e77326705614c9f8878','Share':'61fabad13dfece066b15583141b9cd2165f5cc26','project.yml':'47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94'}
POST={'DuoReader/AtlasCard.swift':'9c4bd43f801ef2334327060da8a38797f26e57c176c597f23bcefc0ad70fc737','DuoReader/AtlasTopicCheck.swift':'1bbd911e25520b68e2eeb5b11fd6515fccf06b6130897030baca7fa3247feb9d','DuoReader/StarAtlas.swift':'a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9','DuoReader/LampSettings.swift':'7da1bd773c28b1cf7f4dc82704aaf0acc61cd59ce8cb2bae521de221be4ae0b5','DuoReader/LocalInsightRequest.swift':'3edca6c801edd1fc136851c8bc84672f039e01864bd285bf4642b2132a114212'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def pin(repo,ref,path,digest):
 p=repo/path;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and sha(raw)==digest and git(repo,'show',ref+':'+path)==raw,'reviewed input drift '+path);return raw
def render(repo):
 repo=Path(repo).resolve();need(Path.cwd().resolve()==repo,'exact repository root required');ref=git(repo,'rev-parse','HEAD').decode().strip()
 git(repo,'merge-base','--is-ancestor',BASE,ref)
 pin(repo,ref,PRIOR,PRIOR_SHA);m=json.loads(pin(repo,ref,MATRIX,MATRIX_SHA))['actual_second'];need(m['activation']==BASE,'actual second compile identity')
 spec=importlib.util.spec_from_file_location('e07_exact_second',repo/PRIOR);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
 _,_,overlay,_,g,_=prior.load(repo,ref);initial,final=overlay.reconstruct(repo,ref,fixture_bytes=False)
 need(initial==m['initial'] and {p:sha(v) for p,v in final.items()}==m['final'] and len(final)==30,'exact historical final30')
 for p,d in POST.items():need(sha(final[p])==d,'exact E07 previously compiled source changed '+p)
 for p,d in TREES.items():need(git(repo,'rev-parse',ref+':'+p).decode().strip()==d,'formal tree drift '+p)
 need(not git(repo,'status','--porcelain','--',*TREES),'dirty formal source')
 rows={};raw=git(repo,'archive','--format=tar',ref,*TREES)
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as tar:
  for e in tar:
   path=Path(e.name);need(not path.is_absolute() and '..' not in path.parts and path.parts[0] in TREES,'archive path')
   if e.isdir():continue
   need(e.isfile() and e.name not in rows,'archive member');rows[e.name]=tar.extractfile(e).read()
 for p,d in initial.items():need((sha(rows[p]) if p in rows else None)==d,'prepared initial path '+p)
 rows.update(final);test=Path(__file__).with_name('LocalInsightConsentUITests.swift')
 need(TEST not in rows and test.resolve()==test and sha(test.read_bytes())==TEST_SHA,'exact new test-only source')
 rows[TEST]=test.read_bytes()
 return rows,dict(sourceCommit=ref,formal=TREES,actualFinal30=m['final'],e07=POST,case=CASE,sourceSHA256={p:sha(b) for p,b in sorted(rows.items())},diagnosticDelta={TEST:TEST_SHA},scope='normal UI local consent only; no inference')
def prepare(repo,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint build')
 rows,manifest=render(repo);out.mkdir(mode=0o700)
 for p,b in rows.items():
  target=out/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b);target.chmod(0o644)
 return manifest
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--out',required=True);a=p.parse_args();m=prepare(a.repo,a.out);print('E07 UI SOURCE ONLY',len(m['sourceSHA256']))
