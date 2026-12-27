"""Exact formal hosted XCTest one-file dormant preparation; never calls Xcode."""
from pathlib import Path
import hashlib,importlib.util,json,subprocess,sys,tempfile
import yaml
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
ACT='4aa692301e70d4169c569963324a4852dd2e34fd'
JOINT='8fe7590adc0fdedff1262916dce9e0383658c656'
POST='e39982fb4b8e7dee3f06fc69df601c95a07c9b9cd1e2d6082c2c06b63d22e96f'
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PATH='DuoReaderUITests/DOCXFormalBaselineRestoreTests.swift'
CASE='DuoReaderUITests/DOCXFormalBaselineRestoreTests/testExportDOCXAndReopen'
OLD='ci/docx-nonzero-anchor-draft';PICK='ci/docx-anchor-picker-draft/picker.py'
PDF='ci/pdf-dual-picker-draft/root_ready.py';RESTORE='ci/docx-anchor-joint-restore-draft/restore.py'
def need(a,b):
 if not a:raise ValueError(b)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(r,*args):return subprocess.check_output(['git','--no-replace-objects','-C',str(r),*args],timeout=120)
def manifest(raw):
 p=yaml.safe_load(raw);a,e,t=(p['targets'][x] for x in ('DuoReader','BookShare','DuoReaderUITests'))
 need(set(p['targets'])=={'DuoReader','BookShare','DuoReaderUITests'},'unexpected target')
 need(a['sources']==['Config/Inbox.swift',{'path':'DuoReader','excludes':['library.jpg']}] and e['sources']==['Share','Config/Inbox.swift'],'App/share source overlap')
 need(t['sources']==['DuoReaderUITests'] and t['type']=='bundle.ui-testing' and t['dependencies']==[{'target':'DuoReader'}] and t['settings']['base']['TEST_TARGET_NAME']=='DuoReader','exact formal hosted test scope')
 need(a['settings']['base']['PRODUCT_BUNDLE_IDENTIFIER']=='com.jin.duoreader','exact formal host app ID')
 need(p['schemes']['DuoReader']['test']['targets']==['DuoReaderUITests'],'exact formal scheme test target')
def candidate(r):
 def load(path,name):
  spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj
 with tempfile.TemporaryDirectory() as d:
  root=Path(d)
  for f in [f'{OLD}/fixture.py',f'{OLD}/source.py',PICK,PDF,*('ci/docx-d09/'+n for n in ('DOCXRootTests.swift','Courier.swift','project.yml'))]:
   p=root/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(git(r,'show',ACT+':'+f))
  sys.path.insert(0,str(root/OLD))
  try:src=load(root/OLD/'source.py','hosted_old').sources(root)['DOCXRootTests.swift'].encode()
  finally:sys.path.pop(0)
  p=load(root/PICK,'hosted_semantic');src=p.transform(src,root)
  f=root/RESTORE;f.parent.mkdir();f.write_bytes(git(r,'show',JOINT+':'+RESTORE));j=load(f,'hosted_joint')
  s=src.decode();need(sha(src)==j.PRE and s.count(j.OLD)==1,'exact joint source');src=s.replace(j.OLD,j.NEW,1).encode()
 need(sha(src)==POST,'exact historical XCTest body');a=b'final class DOCXRootTests:';b=b'final class DOCXFormalBaselineRestoreTests:'
 need(src.count(a)==1,'exact class declaration');new=src.replace(a,b,1)
 need(new.replace(b,a,1)==src and b'let reader = XCUIApplication()' in new and b'launchArguments' not in new,'only class changed; original normal host')
 return new
def verify(r,expected=None):
 need(git(r,'rev-parse','HEAD').decode().strip()==BASE,'exact formal detached HEAD')
 raw=git(r,'show',BASE+':project.yml');need((r/'project.yml').read_bytes()==raw,'formal manifest changed');manifest(raw)
 names=git(r,'ls-tree','-r','--name-only',BASE,'--','DuoReaderUITests').decode().splitlines()
 need(PATH not in names and not any(b'DOCXFormalBaselineRestoreTests' in git(r,'show',BASE+':'+p) for p in names),'existing test class collision')
 need(not pathlib_symlinks(r),'symlink product/test path')
 # Inspect actual files directly, independent of assume-unchanged/ignore behavior.
 for item in git(r,'ls-tree','-r','-z',BASE,'--',*SCOPE).split(b'\x00'):
  if not item:continue
  mode,kind,blobpath=item.split(b' ',2);oid,p=blobpath.split(b'\t',1)
  f=r/p.decode();need(kind==b'blob' and f.is_file() and not f.is_symlink() and f.read_bytes()==git(r,'cat-file','blob',oid.decode()) and mode.decode()==('100755' if f.stat().st_mode&0o100 else '100644'),'altered formal tracked product/test '+p.decode())
 need(not git(r,'diff','--cached','--name-only',BASE),'staged change')
 paths={p.relative_to(r).as_posix() for scope in SCOPE for p in ((r/scope).rglob('*') if (r/scope).is_dir() else [r/scope]) if p.is_file()}
 tracked=set(git(r,'ls-tree','-r','--name-only',BASE,'--',*SCOPE).decode().splitlines())
 need(paths==tracked|({PATH} if expected is not None else set()),'test-only exact one-file scope')
 if expected is not None:
  p=r/PATH;need(p.read_bytes()==expected and p.stat().st_mode&0o777==0o644,'exact emitted test mode/content')
def pathlib_symlinks(r):
 return [x for scope in SCOPE for x in [r/scope,*((r/scope).rglob('*') if (r/scope).is_dir() else [])] if x.is_symlink()]
if __name__=='__main__':
 r=Path(sys.argv[1]).resolve()
 need(subprocess.run(['git','-C',str(r),'symbolic-ref','--quiet','HEAD'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==1,'detached only')
 verify(r);b=candidate(r);f=r/PATH
 with f.open('xb') as file:file.write(b)
 f.chmod(0o644)
 verify(r,b)
 print(json.dumps(dict(case=CASE,add=PATH,swift_sha256=sha(b),formal_manifest_sha256=sha((r/'project.yml').read_bytes()),actualXcode=False,actualNative=False),sort_keys=True))
