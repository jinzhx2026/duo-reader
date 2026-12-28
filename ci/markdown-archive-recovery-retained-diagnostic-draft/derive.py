"""Inert Markdown retained-host fixed-stage failure diagnostic; no runner/activation."""
import hashlib,subprocess as sp
ACT='5f11c8ef41703280ec4e2121f30c2f2e902f2b22';TREE='6a5812553d7b9678c1555c85006b37edd7c2952f';PATH='ci/markdown-archive-recovery-retained-host-draft/execute.py'
PIN='6894411af16153fc9616a4294f36bd368eaf586f4eba2acc68230b23e63a4df9'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
BASE_HOST=r'''def host(source,work,deadline):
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
'''
NEW_HOST=r'''def host(source,work,deadline):
 stage='PLATFORM';reason='CHECK'
 try:
  need(platform.system()=='Darwin' and platform.machine()=='arm64')
  stage='SOURCE_ENTRY';verify(source)
  stage='WORKSPACE'
  need(source.parent==work.parent and source!=work and not work.exists())
  work.mkdir(mode=0o700)
  for n in ('home','tmp','module-cache'):(work/n).mkdir(mode=0o700)
  env={'HOME':str(work/'home'),'TMPDIR':str(work/'tmp'),'PATH':os.environ['PATH'],'LANG':'en_US.UTF-8','DEVELOPER_DIR':DEVELOPER}
  end=min(deadline,time.monotonic()+LIMIT)
  def command(label,args,cap):
   nonlocal stage,reason
   stage=label;reason='RESERVE'
   remaining=end-time.monotonic();need(remaining>5)
   reason='BOUNDED_COMMAND'
   r=bounded(args,min(cap,remaining-5),work,env)
   reason='COMMAND_RESULT';need(r.returncode==0 and time.monotonic()<=end)
   reason='CHECK';return r
  need(command('XCODE_VERSION',['xcodebuild','-version'],30).stdout.decode().strip()=='Xcode 27.3\nBuild version 27C47')
  stage='DEVELOPER_PATH';dev=str(Path(DEVELOPER).resolve(strict=True));need(dev in (DEVELOPER,RC))
  xr=['xcrun','--sdk','macosx'];sdk=command('SDK_PATH',xr+['--show-sdk-path'],30).stdout.decode().strip()
  need(sdk==dev+SDK_SUFFIX and command('SDK_VERSION',xr+['--show-sdk-version'],30).stdout.decode().strip()=='27.3')
  swift=command('SWIFT_VERSION',xr+['swiftc','--version'],30).stdout.decode().strip();need(swift.startswith('Apple Swift version ') and any(re.fullmatch(r'Target: arm64-apple-macosx[0-9.]+',l) for l in swift.splitlines()))
  binary=work/'md-recovery-check';command('COMPILE',xr+['swiftc','-sdk',sdk,'-swift-version','5','-parse-as-library','-module-cache-path',str(work/'module-cache'),*[str(source/n) for n in PINS],'-o',str(binary)],120)
  stage='BINARY';need(binary.is_file() and not binary.is_symlink() and binary.stat().st_nlink==1)
  need(command('ARCH',['xcrun','lipo','-archs',str(binary)],20).stdout.decode().strip()=='arm64')
  stage='SOURCE_BEFORE_FIXTURE';verify(source);r=command('FIXTURE',[str(binary)],30)
  need(r.stdout==b'MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK\n' and r.stderr==b'')
  stage='SOURCE_AFTER_FIXTURE';verify(source)
  print(SUCCESS,flush=True)
 except Exception:
  print('MARKDOWN RETAINED HOST '+stage+' '+reason+' BLOCKED',flush=True)
  raise
'''
OLD_MAIN="  else:reserve(a.deadline,300);host(a.source,a.work,a.deadline)"
NEW_MAIN="""  else:
   try:reserve(a.deadline,300)
   except Exception:
    print('MARKDOWN RETAINED HOST ENTRY RESERVE BLOCKED',flush=True)
    raise
   host(a.source,a.work,a.deadline)"""
def derive(raw):
    need(sha(raw)==PIN,'exact consumed retained host source')
    s=raw.decode()
    need(s.count(BASE_HOST)==s.count(OLD_MAIN)==1,'exact source anchors')
    out=s.replace(BASE_HOST,NEW_HOST,1).replace(OLD_MAIN,NEW_MAIN,1)
    need(out.replace(NEW_HOST,BASE_HOST,1).replace(NEW_MAIN,OLD_MAIN,1)==s,'exact inverse')
    return out.encode()
def source(repo):
    need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==TREE,'exact consumed activation tree')
    return git(repo,'show',ACT+':'+PATH)
