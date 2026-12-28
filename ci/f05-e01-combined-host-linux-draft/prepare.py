"""Prepare exact F05 actual-host input closure with only E01 ReadingRecord delta."""
import argparse,hashlib,json,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
sys.dont_write_bytecode=True
OLD='35f00c397971bb9333ddaac4f35d5c1afbcabdbf';OLD_TREE='01a2e973bfb38ad47f3f4c96f5b9899db83787ca'
E01='33f9bff5b77ac5cd9db761cfde4c9de8b4317582';E01_TREE='5960506dbd51f582f677b69c308256ce2191443b'
COMPOSE='8c8be958b8452c831d737a228fca07caa0ad0273';COMPOSE_TREE='62fca5a22ecc85db3649de76921f64963ace2c0a'
ACT='c4bd3cedcb1415eb394066edd71bcbba2d9ba100';ACT_TREE='cf265d51c9e6b14e0b5bb2902e3b4674b8830e68'
CHECK='ci/f05-sibling-title-draft/check.py';CHECK_SHA='c81df7a6a4c529e18c79ab1d4adadf4f7ef43fc7a6c6498e123f83ef368658e1'
PATCH='ci/e01-imported-note-integrity-draft/imported-note-integrity.patch';PATCH_SHA='7eeb0f6386dbe8ea3da6b0d0e59124a255f8caceb59056fbfbe4a2b54936cacb'
MANIFEST='ci/e01-f05-selected-composition-draft/manifest.json';MANIFEST_SHA='f922b461c8a330a8cf6b1f7e1948921d0ac10aa2cb47c715b51830740e327f6a'
RECORD='DuoReader/ReadingRecord.swift';PRE='fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6';POST='2a1c4cde292da7151c4aa59972daf0c8760967d8a23a3cec36ed725ce43043a0'
HOST={'DuoReader/AtlasTopicSourceRoute.swift':'0a5e0ebfb5c8f9edd4057a8ac9d2924691f4360ce1868f59bdb8962210fa2fd9','DuoReader/KnowledgeMap.swift':'a367928a70caa9e784328fa302755cb6ebece24db638b4b0ae6cb46af9dce9ed','DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8',RECORD:POST,'DuoReader/ReadingWindow.swift':'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff','DuoReader/ReaderLayout.swift':'66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06'}
FIXTURE='SiblingTitleTests.swift';FIXTURE_SHA='1242767ce80302b60c6dd84036505542955514913624717a8ee14e83dbf64ab9'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,umask=0o022)
def exact(repo,ref,path,freeze,h):
 p=repo/path;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and raw==git(repo,'show',freeze+':'+path)==git(repo,'show',ref+':'+path) and sha(raw)==h,'exact official source '+path);return raw
def record(raw,patch):
 need(sha(raw)==PRE and sha(patch)==PATCH_SHA,'exact independent record preimage and E01 patch')
 paths=re.findall(rb'(?m)^--- a/([^\n]+)\n\+\+\+ b/\1\n',patch)
 need(set(paths)=={b'DuoReader/PersonalShelf.swift',RECORD.encode(),b'DuoReader/ReadingNote.swift'} and len(paths)==3,'exact original E01 scope')
 with tempfile.TemporaryDirectory(prefix='f05-e01-record-') as d:
  root=Path(d);p=root/RECORD;p.parent.mkdir();p.write_bytes(raw);p.chmod(0o644);pf=root/'patch';pf.write_bytes(patch)
  args=('apply','--include='+RECORD,'--whitespace=error')
  git(root,*args,'--check',str(pf));git(root,*args,str(pf));post=p.read_bytes()
  need(sha(post)==POST and p.stat().st_mode&0o777==0o644 and {str(x.relative_to(root)) for x in root.rglob('*') if x.is_file()}=={RECORD,'patch'},'exact scoped derived postimage')
  git(root,*args,'--reverse','--check',str(pf));git(root,*args,'--reverse',str(pf));need(p.read_bytes()==raw and p.stat().st_mode&0o777==0o644,'exact reversal')
 return post
def load(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact detached checkout')
 for r,t in ((OLD,OLD_TREE),(E01,E01_TREE),(COMPOSE,COMPOSE_TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact frozen source/actual tree');git(repo,'merge-base','--is-ancestor',r,ref)
 m=types.ModuleType('actual_f05_sibling');m.__file__=str(repo/CHECK)
 exec(compile(exact(repo,ref,CHECK,OLD,CHECK_SHA),m.__file__,'exec'),m.__dict__)
 _,host,fixture=m.load(repo,ref)
 need({n:sha(b) for n,b in host.items()}=={**HOST,RECORD:PRE} and sha(fixture)==FIXTURE_SHA,'exact actual old six-file closure and fixture')
 manifest=json.loads(exact(repo,ref,MANIFEST,COMPOSE,MANIFEST_SHA))
 need(manifest['newFullSHA']=='11f45eea2d9c080790e039de4f173149e2a1afed591da746c458e4339ffdbdab' and manifest['F05HostChanged']=={RECORD:dict(before=PRE,after=POST)} and all(manifest['fullMap'][n]==h for n,h in HOST.items()),'exact new composition closure')
 after={**host,RECORD:record(host[RECORD],exact(repo,ref,PATCH,E01,PATCH_SHA))}
 need({n:sha(b) for n,b in after.items()}==HOST and {n for n in host if host[n]!=after[n]}=={RECORD},'exact only changed actual host dependency')
 return after,fixture
def prepare(repo,ref,out):
 repo,out=Path(repo).resolve(),Path(out).resolve();need(out.is_dir() and not any(out.iterdir()) and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh isolated output')
 host,fixture=load(repo,ref)
 for n,raw in {**host,FIXTURE:fixture}.items():
  with (out/Path(n).name).open('xb') as f:f.write(raw)
 return {n:sha(b) for n,b in host.items()}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--ref',required=True);p.add_argument('--out',required=True,type=Path);a=p.parse_args();prepare(a.repo,a.ref,a.out);print('F05_E01_COMBINED_CLOSURE_SOURCE_ONLY_OK')
