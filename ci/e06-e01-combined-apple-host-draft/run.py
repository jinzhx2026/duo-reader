"""Exact old E06 Apple host pipeline, changed only E01 ReadingRecord extracted bytes."""
import argparse,hashlib,json,os,subprocess as sp,sys,tempfile,types
from pathlib import Path
sys.dont_write_bytecode=True
OLD='ci/e06-chapter-host-dependency-draft/run.py';OLD_SHA='4d78ebbe64ae54284a8464ffedd6bd1e4cff9302020d6e76eefb9cd8cc1673ad';FREEZE='f37a9432078a6ac77e05f75cf5f9d5380f5e9a04';TREE='efdfeda0ff7b8e5dbc6c93e4e1a07265dc808e40'
ACT='7e385bf5368e89d05e8c1f7f1c703a4718aae431';ATREE='9ee4ea9ce588530bf58c1fa3a6fcab74788fd36d'
ADAPTER='ci/f05-e01-combined-host-linux-draft/prepare.py';ADAPTER_SHA='bab0b5f72cc2b387598513c3bed582aba819cbbdf7ddb8c0e7aff439bd871787';AFREEZE='b7b57ede349988f9b0122cd10a4d7a61534e2de8';AT='0ca48b85d422f84b54dd364ec70131b2341bd604'
E01='33f9bff5b77ac5cd9db761cfde4c9de8b4317582';ETREE='5960506dbd51f582f677b69c308256ce2191443b'
COMPOSE='8c8be958b8452c831d737a228fca07caa0ad0273';CTREE='62fca5a22ecc85db3649de76921f64963ace2c0a'
PATCH='ci/e01-imported-note-integrity-draft/imported-note-integrity.patch';PATCH_SHA='7eeb0f6386dbe8ea3da6b0d0e59124a255f8caceb59056fbfbe4a2b54936cacb'
MANIFEST='ci/e01-f05-selected-composition-draft/manifest.json';MSHA='f922b461c8a330a8cf6b1f7e1948921d0ac10aa2cb47c715b51830740e327f6a'
RECORD='ReadingRecord.swift';PRE='fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6';POST='2a1c4cde292da7151c4aa59972daf0c8760967d8a23a3cec36ed725ce43043a0'
EXPECTED={'ChapterSnapshotProvenance.swift':'8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983','CollectionPassagesSource.swift':'9631461b0d81fe468d13fb413dc21fa6fcc72a99f5f491f348219d42b04c62f0','EPUBChapterProvenance.swift':'7039d013e44bb8f8a54ff85a496ddf409084911c79c4681b885dd88764e94f1b','ImportedBook.swift':'160c170de3b04af29d4973af9b025677ac737a592aae5028678f635f21d44e03',RECORD:POST,'ReadingWindow.swift':'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff','VolumeSnapshot.swift':'6e883c8fb3a6cd6aa85073f21b6227bb53d95edde573113293587bd7253b55e3','ReaderLayout.swift':'66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06'}
SOURCE_MARKER='E06_E01_COMBINED_DEPENDENCY_SOURCE_ONLY_OK';HOST_MARKER='E06_E01_COMBINED_DEPENDENCY_HOST_OK'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,umask=0o022)
def exact(root,ref,p,freeze,h):
 q=root/p;raw=q.read_bytes();need(q.resolve()==q and q.is_file() and q.stat().st_nlink==1 and raw==git(root,'show',freeze+':'+p)==git(root,'show',ref+':'+p) and sha(raw)==h,'exact frozen source '+p);return raw
def module(root,ref,p,freeze,h,name):
 m=types.ModuleType(name);m.__file__=str(root/p);exec(compile(exact(root,ref,p,freeze,h),m.__file__,'exec'),m.__dict__);return m
def load(root,ref):
 root=Path(root).resolve();need(Path.cwd().resolve()==root and git(root,'rev-parse','HEAD').decode().strip()==ref,'exact detached checkout')
 for r,t in ((FREEZE,TREE),(ACT,ATREE),(AFREEZE,AT),(E01,ETREE),(COMPOSE,CTREE)):
  need(git(root,'rev-parse',r+'^{tree}').decode().strip()==t,'exact source/activation tree');git(root,'merge-base','--is-ancestor',r,ref)
 old=module(root,ref,OLD,FREEZE,OLD_SHA,'e06_old_actual_host')
 patcher=module(root,ref,ADAPTER,AFREEZE,ADAPTER_SHA,'exact_record_patch_only')
 manifest=json.loads(exact(root,ref,MANIFEST,COMPOSE,MSHA))
 need(manifest['newFullSHA']=='11f45eea2d9c080790e039de4f173149e2a1afed591da746c458e4339ffdbdab' and manifest['E06HostChanged']=={RECORD:dict(before=PRE,after=POST)} and manifest['fullMap']['DuoReader/ReadingRecord.swift']==POST,'exact combined dependency changed map')
 patch=exact(root,ref,PATCH,E01,PATCH_SHA)
 original=old.load(root,ref);need(original[-1]=={**EXPECTED,RECORD:PRE},'exact original eight input extracts')
 need(original[0].ZIP=={'commit':'02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0','url':'https://github.com/weichsel/ZIPFoundation.git','version':'0.9.19'},'exact original library')
 new=original[:-1]+(EXPECTED.copy(),)
 old_extract=old.extract
 def extract(root,ref,out,loaded):
  need(loaded[-1]==EXPECTED,'exact new closure')
  old_extract(root,ref,out,original);old.verify_extract(out,original[-1])
  q=out/RECORD;raw=old.regular(q);post=patcher.record(raw,patch)
  need(sha(post)==POST,'exact E01 record')
  q.write_bytes(post);old.verify_extract(out,EXPECTED)
 old.extract=extract
 return old,new
def check(root,ref,old,loaded):
 with tempfile.TemporaryDirectory(prefix='e06-e01-combined-source-') as d:
  work=Path(d).resolve();old.extract(root,ref,work/'extract',loaded);old.make_fixtures(root,work,loaded)
 print(SOURCE_MARKER,flush=True)
def host(root,ref,old,loaded):
 _,_,toolchain,_,_,g,first,_,_,_=loaded
 sdk=toolchain.toolchain(g,first)
 with tempfile.TemporaryDirectory(prefix='e06-e01-combined-apple-host-') as d:
  ok=old.host(root,ref,loaded,sdk,Path(d).resolve())
 need(ok,'E06 combined dependency host failed')
 print(HOST_MARKER,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','host'));p.add_argument('--ref',required=True);a=p.parse_args();root=Path.cwd().resolve();old,loaded=load(root,a.ref);(check if a.mode=='check' else host)(root,a.ref,old,loaded)
