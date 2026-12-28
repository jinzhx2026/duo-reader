"""Retained public/synthetic scratch; direct command evidence only."""
import argparse,hashlib,os,platform,re,selectors,stat,subprocess as sp,sys,time,types,tempfile,math
from pathlib import Path
FREEZE='f821136ba2e7f30f6ac5dce52825c84aa1ebcd0a'
SOURCE='ci/markdown-archive-recovery-draft'
PINS={'MarkdownArchive.swift':'d01d746258d32dab56a0179ff67d3c8cd718e0ba4fe97a3a4eabea959872f7c6','MarkdownPreview.swift':'e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20','MarkdownRecoveryAdmission.swift':'6e11cdc0d97144211f7977761feab327e86fe558c114b8e8ba930c9f673b24f3','MarkdownRecoveryChecks.swift':'012cb73121e47b3ec7dab0beb1f252c9dd8c8dd4bbe8a6a637abef26820b857b'}
DEVELOPER='/Applications/Xcode_27.3.app/Contents/Developer';RC='/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer'
SDK_SUFFIX='/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk';LIMIT=300;MAX_STREAM=1<<20
STATIC='MARKDOWN RETAINED EXACT SOURCE VERIFIED';SUCCESS='MARKDOWN ARCHIVE RECOVERY APPLE FIXTURE OBSERVED'
def need(ok):
 if not ok:raise ValueError('fixed guard')
def stop_direct(p):
 # Same direct-child-only policy as the authenticated DOCX retained outer.
 try:
  flags=os.WEXITED|os.WNOHANG|os.WNOWAIT
  def live():
   x=os.waitid(os.P_PID,p.pid,flags)
   return x is None or x.si_pid==0
  if type(p.pid) is int and p.pid>0 and live():
   if os.getpgid(p.pid)==p.pid and os.getsid(p.pid)==p.pid and live():
    try:p.kill()
    except ProcessLookupError:pass
 except (AttributeError,OSError,ValueError,TypeError,NotImplementedError):pass
 try:p.wait(timeout=5)
 except (sp.TimeoutExpired,OSError):pass
def bounded(argv,seconds,cwd,env):
 end=time.monotonic()+seconds
 p=sp.Popen(argv,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,start_new_session=True,cwd=cwd,env=env)
 try:
  streams={p.stdout.fileno():bytearray(),p.stderr.fileno():bytearray()}
  with selectors.DefaultSelector() as sel:
   for fd in streams:sel.register(fd,selectors.EVENT_READ)
   while sel.get_map():
    left=end-time.monotonic();need(left>0)
    for k,_ in sel.select(left):
     chunk=os.read(k.fd,min(65536,MAX_STREAM+1-len(streams[k.fd])))
     if not chunk:sel.unregister(k.fd);continue
     streams[k.fd].extend(chunk);need(len(streams[k.fd])<=MAX_STREAM)
  left=end-time.monotonic();need(left>0)
  rc=p.wait(timeout=left);need(time.monotonic()<=end)
  return sp.CompletedProcess(argv,rc,bytes(streams[p.stdout.fileno()]),bytes(streams[p.stderr.fileno()]))
 except BaseException:
  if p.returncode is None:stop_direct(p)
  raise
 finally:p.stdout.close();p.stderr.close()
def verify(folder):
 need(folder.is_dir() and folder.resolve()==folder and set(p.name for p in folder.iterdir())==set(PINS))
 for n,h in PINS.items():
  p=folder/n;s=p.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and p.resolve()==p and 0<s.st_size<=MAX_STREAM and hashlib.sha256(p.read_bytes()).hexdigest()==h)
class RetainedTemporaryDirectory:
 def __init__(self,suffix=None,prefix=None,dir=None):self.name=tempfile.mkdtemp(suffix=suffix,prefix=prefix,dir=dir)
 def __enter__(self):return self.name
 def __exit__(self,*_):return False
 def cleanup(self):pass
def extract(repo,source):
 # Invoked only as bounded source child; all generated public inputs retained.
 tempfile.TemporaryDirectory=RetainedTemporaryDirectory
 p=repo/SOURCE/'check.py';raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()=='e9d34f16593d6eb4cd077702189057aafa92994cf9d73dde7536f5def21095a7')
 m=types.ModuleType('exact_markdown');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 report,files=m.audit(repo)
 need(report=={'path':'DuoReader/CollectionStore.swift','before':'df860a7193aa1f0600af23b8c66232fa9e6ee1640a1c30cbaf936391fe84da50','after':'ec02d3f23a3a4314a08a4af5296517461f83dfdc8fb8cbc084f3cddd174cdc13','patch':'b364943365927e75e97dab9b85121d6524e92e2a524d13bb0cc9959805543c75','extracts':{n:h for n,h in PINS.items() if n!='MarkdownRecoveryChecks.swift'}})
 files['MarkdownRecoveryChecks.swift']=(repo/SOURCE/'MarkdownRecoveryChecks.swift').read_bytes()
 source.mkdir(mode=0o700)
 for n,b in files.items():
  with (source/n).open('xb') as f:f.write(b)
 verify(source)
def reserve(deadline,seconds):
 remaining=deadline-time.monotonic();need(math.isfinite(remaining) and seconds<=remaining<=600)
def host(source,work,deadline):
 need(platform.system()=='Darwin' and platform.machine()=='arm64');verify(source)
 need(source.parent==work.parent and source!=work and not work.exists())
 work.mkdir(mode=0o700)
 for n in ('home','tmp','module-cache'):(work/n).mkdir(mode=0o700)
 env={'HOME':str(work/'home'),'TMPDIR':str(work/'tmp'),'PATH':os.environ['PATH'],'LANG':'en_US.UTF-8','DEVELOPER_DIR':DEVELOPER}
 end=min(deadline,time.monotonic()+LIMIT)
 def command(args,cap):
  remaining=end-time.monotonic();need(remaining>5)
  r=bounded(args,min(cap,remaining-5),work,env);need(r.returncode==0 and time.monotonic()<=end);return r
 need(command(['xcodebuild','-version'],30).stdout.decode().strip()=='Xcode 27.3\nBuild version 27C47')
 dev=str(Path(DEVELOPER).resolve(strict=True));need(dev in (DEVELOPER,RC))
 xr=['xcrun','--sdk','macosx'];sdk=command(xr+['--show-sdk-path'],30).stdout.decode().strip()
 need(sdk==dev+SDK_SUFFIX and command(xr+['--show-sdk-version'],30).stdout.decode().strip()=='27.3')
 swift=command(xr+['swiftc','--version'],30).stdout.decode().strip();need(swift.startswith('Apple Swift version ') and any(re.fullmatch(r'Target: arm64-apple-macosx[0-9.]+',l) for l in swift.splitlines()))
 binary=work/'md-recovery-check';command(xr+['swiftc','-sdk',sdk,'-swift-version','5','-parse-as-library','-module-cache-path',str(work/'module-cache'),*[str(source/n) for n in PINS],'-o',str(binary)],120)
 need(binary.is_file() and not binary.is_symlink() and binary.stat().st_nlink==1)
 need(command(['xcrun','lipo','-archs',str(binary)],20).stdout.decode().strip()=='arm64')
 verify(source);r=command([str(binary)],30)
 need(r.stdout==b'MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK\n' and r.stderr==b'');verify(source)
 print(SUCCESS,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('extract','source','host'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--work',type=Path);p.add_argument('--deadline',type=float,required=True);a=p.parse_args()
 try:
  if a.mode=='extract':extract(a.repo,a.source)
  elif a.mode=='source':
   reserve(a.deadline,365);r=bounded([sys.executable,'-I','-B',__file__,'extract','--repo',str(a.repo),'--source',str(a.source),'--deadline',str(a.deadline)],60,a.repo,dict(os.environ));need(r.returncode==0 and not r.stdout and not r.stderr);verify(a.source);print(STATIC,flush=True)
  else:reserve(a.deadline,300);host(a.source,a.work,a.deadline)
 except Exception:print('MARKDOWN RETAINED BLOCKED',flush=True);raise SystemExit(1)
