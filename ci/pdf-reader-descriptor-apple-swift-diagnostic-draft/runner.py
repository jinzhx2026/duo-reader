"""Dormant standalone Mac PDF descriptor regression; no workflow or app."""
import hashlib, os, platform, pwd, re, selectors, stat, subprocess as sp, sys, tempfile, time, types
from pathlib import Path

FREEZE='a31074cbf52180d17a326570a21ac7e8cab9b32e'
BASE='1cb3f3a3adabc40d4673681fe33a99b92338d3b9'
FOLDER='ci/pdf-reader-descriptor-draft'
PINS={
 'derive.py':'e0a782b1ae0c30806de29981c2a6a700aa7598f235a28b955d490508e486f81e',
 'test_source.py':'72729b3aabcc7bebf76c38ff3417ef0e8d8ec0e1111d8019d9a97ad58f7633f5',
 'PDFDescriptorChecks.swift':'764ba4386f9df13a831376e5bcb3d48ad9afa67c621042b2b1b9644d00e493c5',
 'README.md':'e899e4f85d818a6c00588ac232364b0ac04866f4e8e719cfbfb7c2c0f6345eef',
}
PDF='DuoReader/PDFVolume.swift'
PRE='8c84c07f334dce8a4dc1eeb6c7649c3cce553dd68cb2c8f315308b96bef85fa3'
HOST='107a3e44f86db513b7b1c3b5575b4e31d4ab33a045f7e10675b95f437c8d0938'
DEVELOPER='/Applications/Xcode_27.3.app/Contents/Developer'
RC='/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer'
DEVELOPER_RC=RC
E02_REF='559f7a9b8d026c4a585d728f425196d2d882de24'
E02_PATH='ci/e02-printed-page-decoration-apple-outer-draft/execute.py'
E02_SHA='c6dbc1182a272cb4fc9d646b826bb84c3fb489689535c7bfe0a47c80f2498c99'
SUCCESS=b'PDF_DESCRIPTOR_SYNTHETIC_INTERLEAVING_ONLY_OK\n'
LEGACY_REJECTED=b'PDF_LEGACY_READ_REJECTED_AFTER_SYNTHETIC_SWAP\n'
def require(ok):
 if not ok: raise ValueError('exact PDF host gate')
def need(ok,msg='guard'):
 if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def exact_once(raw,old,new):
 require(raw.count(old)==1);return raw.replace(old,new,1)
OLD_ROOT=b'''        let root = fm.temporaryDirectory.appendingPathComponent("pdf-descriptor-" + UUID().uuidString)
        try fm.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? fm.removeItem(at: root) }
'''
NEW_ROOT=b'''        // Retain this private synthetic root, including on failure.
        let tmp = URL(fileURLWithPath: ProcessInfo.processInfo.environment["TMPDIR"]!)
        precondition(fm.temporaryDirectory.resolvingSymlinksInPath().path ==
                     tmp.resolvingSymlinksInPath().path)
        let root = fm.temporaryDirectory.appendingPathComponent("pdf-descriptor-" + UUID().uuidString)
        try fm.createDirectory(at: root, withIntermediateDirectories: false)
'''
OLD_LEGACY=b'        let legacy = try LegacyPDFRead.read(input, id: digest)\n'
NEW_LEGACY=b'''        let legacy: Data
        do { legacy = try LegacyPDFRead.read(input, id: digest) }
        catch {
            precondition(legacyHookRan)
            let physical = try fm.destinationOfSymbolicLink(atPath: input.path)
            precondition(physical == target.path)
            let targetStillExact = try Data(contentsOf: target)
            precondition(targetStillExact == original)
            FileHandle.standardOutput.write(Data("PDF_LEGACY_READ_REJECTED_AFTER_SYNTHETIC_SWAP\\n".utf8))
            return
        }
'''
def fixture(raw):
 require(sha(raw)==PINS['PDFDescriptorChecks.swift'])
 out=exact_once(exact_once(raw,OLD_ROOT,NEW_ROOT),OLD_LEGACY,NEW_LEGACY)
 require(exact_once(exact_once(out,NEW_LEGACY,OLD_LEGACY),NEW_ROOT,OLD_ROOT)==raw)
 require(sha(out)=='e7d83d47e8e1e78c42ce05de84d58efb28a618d018c02f414e428bac2646b24f')
 return out
def git(repo,env,*args):
 return sp.check_output(['/usr/bin/git','--no-replace-objects','-C',str(repo),*args],env=env,timeout=30,stderr=sp.DEVNULL)
def stable_binary(q):
 s=q.lstat();require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and q.resolve()==q and 0<s.st_size<=16*2**20 and os.access(q,os.X_OK))
 raw=q.read_bytes();after=q.lstat()
 require(len(raw)==s.st_size and (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns))
 return sha(raw)
def read_regular(q):
 s=q.lstat();require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and q.resolve()==q and s.st_size<2**20)
 raw=q.read_bytes();end=q.lstat()
 require(len(raw)==s.st_size and (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns,end.st_ctime_ns))
 return raw
def source(repo,env):
 head=git(repo,env,'rev-parse','HEAD').decode().strip()
 require(re.fullmatch('[0-9a-f]{40}',head)!=None)
 for ref in (BASE,FREEZE,E02_REF):git(repo,env,'merge-base','--is-ancestor',ref,head)
 require(not git(repo,env,'status','--porcelain','--untracked-files=all'))
 gate=read_regular(repo/E02_PATH)
 require(sha(gate)==E02_SHA and gate==git(repo,env,'show',E02_REF+':'+E02_PATH)==git(repo,env,'show',head+':'+E02_PATH))
 checked={}
 for n,h in PINS.items():
  path=FOLDER+'/'+n;raw=read_regular(repo/path)
  require(sha(raw)==h and raw==git(repo,env,'show',FREEZE+':'+path)==git(repo,env,'show',head+':'+path))
  checked[n]=raw
 raw=read_regular(repo/PDF)
 require(sha(raw)==PRE and raw==git(repo,env,'show',BASE+':'+PDF)==git(repo,env,'show',FREEZE+':'+PDF)==git(repo,env,'show',head+':'+PDF))
 m=types.ModuleType('exact_pdf_derive');exec(compile(checked['derive.py'],'derive.py','exec'),m.__dict__)
 extract=m.host_extract(raw);require(sha(extract)==HOST)
 return extract,fixture(checked['PDFDescriptorChecks.swift'])
def environment(work,user):
 require(re.fullmatch('[A-Za-z_][A-Za-z0-9_.-]{0,63}',user) is not None)
 for n in ('home','tmp','module-cache'):(work/n).mkdir(mode=0o700)
 return {'USER':user,'LOGNAME':user,'HOME':str(work/'home'),'TMPDIR':str(work/'tmp'),'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LANG':'en_US.UTF-8','DEVELOPER_DIR':DEVELOPER,'GIT_TERMINAL_PROMPT':'0','GIT_NO_REPLACE_OBJECTS':'1','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_CONFIG_SYSTEM':'/dev/null','PYTHONDONTWRITEBYTECODE':'1'}
def outcome(rc,stdout,stderr):
 if rc==0 and stdout==SUCCESS and stderr==b'':return 'ALL_ASSERTIONS'
 if rc==0 and stdout==LEGACY_REJECTED and stderr==b'':return 'LEGACY_NOT_REPRODUCED'
 return 'FIXTURE_BLOCKED'
def command(args,cap,work,env):
 # Finite direct-owned command, strict pipe bytes, separate bounded reap.
 # Descendant processes are never signalled; no whole-job latency claim.
 end=time.monotonic()+cap
 p=sp.Popen([str(x) for x in args],cwd=work,env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
 result=[bytearray(),bytearray()]
 try:
  with selectors.DefaultSelector() as select:
   for k,f in enumerate((p.stdout,p.stderr)):
    os.set_blocking(f.fileno(),False);select.register(f,selectors.EVENT_READ,k)
   while select.get_map():
    left=end-time.monotonic();require(left>0)
    for key,_ in select.select(left):
     chunk=os.read(key.fd,65536)
     if chunk:
      require(len(result[key.data])+len(chunk)<=2**20);result[key.data].extend(chunk)
     else:select.unregister(key.fileobj)
   left=end-time.monotonic();require(left>0)
   rc=p.wait(timeout=left)
  return sp.CompletedProcess(args,rc,*map(bytes,result))
 finally:
  if p.poll() is None:
   p.kill();p.wait(timeout=5)
  for f in (p.stdout,p.stderr):f.close()
def physical_sdk(sdk,developer):
    # Exact rule from the proven E06 canonical SDK adapter, with the
    # production selected-developer check at its caller. Only the two
    # official same-platform names may be a direct alias of one another.
    dev=Path(developer)
    need(dev.resolve(strict=True)==dev and dev.is_dir(),'physical developer')
    parent=dev/'Platforms/MacOSX.platform/Developer/SDKs'
    need(parent.resolve(strict=True)==parent,'physical SDK parent')
    candidate=Path(sdk);official=parent/'MacOSX.sdk'
    need(candidate==parent/'MacOSX27.3.sdk','exact versioned SDK path')
    physical=official.resolve(strict=True)
    need(physical.parent==parent and physical.name in ('MacOSX.sdk','MacOSX27.3.sdk') and physical.is_dir() and candidate.resolve(strict=True)==physical,'same official physical SDK')
    for p in (candidate,official):
        if p.is_symlink():
            link=p.readlink()
            need(link in (Path(physical.name),physical),'direct official SDK alias only')
            link=p.parent/link if not link.is_absolute() else link
            need(not link.is_symlink(),'no chained SDK alias')
    return physical
def selected_developer():
    dev=Path(DEVELOPER).resolve(strict=True)
    need(str(dev) in (DEVELOPER,DEVELOPER_RC) and dev.is_dir(),'exact selected developer')
    return dev
def compiler_path(raw,developer):
    p=Path(raw);bindir=developer/'Toolchains/XcodeDefault.xctoolchain/usr/bin'
    need(p.name=='swiftc' and p.is_absolute() and p.parent.resolve(strict=True)==bindir and bindir.resolve(strict=True)==bindir,'exact selected compiler directory')
    actual=p.resolve(strict=True)
    need(actual.parent==bindir and actual.is_file() and os.access(p,os.X_OK),'selected compiler executable')
    return str(p)
def one_line(raw):
    need(raw.endswith(b'\n') and raw.count(b'\n')==1 and b'\r' not in raw,'one toolchain line')
    return raw[:-1].decode('utf8','strict')
def main(repo):
 stage='PLATFORM'
 try:
  require(platform.system()=='Darwin' and platform.machine()=='arm64')
  require(os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted')
  user=pwd.getpwuid(os.geteuid()).pw_name
  require(re.fullmatch('[A-Za-z_][A-Za-z0-9_.-]{0,63}',user) and user==os.environ.get('USER')==os.environ.get('LOGNAME'))
  require(os.environ.get('DEVELOPER_DIR')==DEVELOPER and os.environ.get('RUNNER_DEBUG','') not in ('1','true'))
  require(not any(os.environ.get(k) for k in ('GH_TOKEN','GITHUB_TOKEN','ACTIONS_RUNTIME_TOKEN','GITHUB_ENV','GITHUB_OUTPUT','GITHUB_STEP_SUMMARY')))
  stage='WORKSPACE'
  temp=Path(os.environ['RUNNER_TEMP']).resolve(strict=True);require(temp.is_dir())
  work=Path(tempfile.mkdtemp(prefix='pdf-descriptor-host-',dir=temp)).resolve();require(stat.S_IMODE(work.stat().st_mode)==0o700)
  env=environment(work,user)
  print('PDF HOST PRIVATE SYNTHETIC WORKSPACE RETAINED',flush=True)
  stage='SOURCE'
  pair=source(repo,env)
  files=(work/'PDFReadExtract.swift',work/'PDFDescriptorChecks.swift')
  for q,b in zip(files,pair):
   with q.open('xb') as f:f.write(b)
  require(tuple(read_regular(q) for q in files)==pair)
  print('PDF HOST EXACT SOURCE VERIFIED',flush=True)
  # Same published E06 apple gate plus actual Markdown Mac SDK/Swift gate.
  developer=selected_developer()
  xr=['/usr/bin/xcrun','--sdk','macosx']
  def checked(args,cap):
   r=command(args,cap,work,env);require(r.returncode==0 and not r.stderr);return r.stdout
  stage='XCODE';require(checked(['/usr/bin/xcodebuild','-version'],30)==b'Xcode 27.3\nBuild version 27C47\n')
  stage='IOS_SDK';require(checked(['/usr/bin/xcrun','--sdk','iphonesimulator','--show-sdk-version'],30).strip()==b'27.3')
  stage='MAC_SDK';sdk=physical_sdk(one_line(checked(xr+['--show-sdk-path'],30)),developer)
  require(one_line(checked(xr+['--show-sdk-version'],30))=='27.3')
  stage='SWIFT_PATH';swift=compiler_path(one_line(checked(xr+['--find','swiftc'],30)),developer)
  stage='SWIFT_COMMAND';r=command([swift,'--version'],30,work,env)
  stage='SWIFT_RC';require(r.returncode==0)
  stage='SWIFT_STDERR';require(not r.stderr)
  stage='SWIFT_UTF8';report=r.stdout.decode('utf8','strict').splitlines()
  stage='SWIFT_VERSION_COUNT';require(sum(x.startswith('Apple Swift version ') for x in report)==1)
  stage='SWIFT_TARGET_COUNT';require(sum(re.fullmatch(r'Target: arm64-apple-macosx[0-9.]+',x) is not None for x in report)==1)
  stage='COMPILE';binary=work/'pdf-descriptor-check'
  require(tuple(read_regular(q) for q in files)==pair)
  checked([swift,'-sdk',sdk,'-swift-version','5','-parse-as-library','-module-cache-path',str(work/'module-cache'),*files,'-o',binary],120)
  stage='ARCH';binary_hash=stable_binary(binary)
  require(checked(['/usr/bin/lipo','-archs',binary],20)==b'arm64\n' and stable_binary(binary)==binary_hash)
  stage='FIXTURE';require(tuple(read_regular(q) for q in files)==pair and stable_binary(binary)==binary_hash)
  r=command([binary],30,work,env)
  stage='FINAL_SOURCE';require(tuple(read_regular(q) for q in files)==pair and source(repo,env)==pair and stable_binary(binary)==binary_hash)
  stage='FINAL_TOOLCHAIN';require(selected_developer()==developer and physical_sdk(str(developer/'Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk'),developer)==sdk and compiler_path(swift,developer)==swift)
  verdict=outcome(r.returncode,r.stdout,r.stderr)
  print('PDF HOST '+verdict,flush=True)
  return 0 if verdict=='ALL_ASSERTIONS' else 1
 except Exception:
  print('PDF HOST '+stage+' BLOCKED',flush=True);return 1
if __name__=='__main__':
 if len(sys.argv)!=2:sys.exit(2)
 sys.exit(main(Path(sys.argv[1]).resolve()))
