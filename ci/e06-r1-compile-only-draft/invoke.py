"""E06 R1 actual simulator diagnostic App/Share/XCT compilation-only; no launch or layout."""
import argparse,base64,os,platform,re,sys,time,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s
SCHEMA='E06-R1-DIAGNOSTIC-COMPILE-1';SCOPE='E06-exact37-plus-R1-diagnostic-actual-compile-only-no-layout'
PHASES=('toolchain','source','metal','generator','build','audit','validate-result')
COMMANDS={'toolchain':(('xcode','developer-realpath','sdk-path','sdk-version','swift-version'),),'source':(('prepare',),),'metal':(('metal-probe','metal-compile','metal-link'),('metal-probe','metal-install','metal-post-install','metal-compile','metal-link')),'generator':(('fetch','unzip','version','generate'),),'build':(('build',),),'audit':(('arch-app','arch-share','arch-runner','arch-xctest'),),'validate-result':((),)}
TOTAL=2400;STREAM_LIMIT=1<<20;TAIL=16<<10;REPORT_LIMIT=4<<20
XCODEGEN_SHA='4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806'
METAL_TEXT=b'#include <metal_stdlib>\nusing namespace metal;\nkernel void probe(device uint *v [[buffer(0)]]) { v[0]=1u; }\n'
def stream(raw):
 s.need(type(raw) is bytes and len(raw)<=STREAM_LIMIT,'bounded private command stream')
 tail=raw[-TAIL:];return dict(bytes=len(raw),sha256=s.sha(raw),tail=base64.b64encode(tail).decode(),tailSHA256=s.sha(tail),tailBytes=len(tail))
class Ledger:
 def __init__(self):self.rows=[]
 def phase(self,n):
  s.need(tuple(r['phase'] for r in self.rows)==PHASES[:len(self.rows)] and n==PHASES[len(self.rows)] and (not self.rows or self.rows[-1]['status']=='ok'),'ordered phase')
  self.rows.append(dict(phase=n,start=time.monotonic(),commands=[]))
 def finish(self,exc=None):
  if not self.rows or 'end' in self.rows[-1]:return
  r=self.rows[-1];r.update(end=time.monotonic(),status='error' if exc else 'ok')
  if exc:r['error']=dict(type=type(exc).__name__,detail=str(exc)[:1000])
 def record(self,label,p):
  row=self.rows[-1];prefix=tuple(c['label'] for c in row['commands'])+(label,)
  s.need(any(prefix==seq[:len(prefix)] for seq in COMMANDS[row['phase']]),'ordered actual command')
  s.need(type(p.returncode) is int,'actual exit')
  row['commands'].append(dict(label=label,returnCode=p.returncode,stdout=stream(p.stdout),stderr=stream(p.stderr)))
def sdk_valid(v,path,developer):return v.developer_valid(developer) and path==developer+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk'
def build_args(derived):
 return ['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-configuration','Debug','-sdk','iphonesimulator','-destination','generic/platform=iOS Simulator','-derivedDataPath',str(derived),'ARCHS=arm64','ONLY_ACTIVE_ARCH=NO','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=NO','DUO_HINGE_FLAG=HAS_XCUI_HINGE SHELF76']
def run(repo,scratch,out,run_id,commit):
 repo,scratch,out=map(lambda p:Path(p).resolve(),(repo,scratch,out))
 s.need(Path.cwd().resolve()==repo and scratch.is_dir() and not scratch.is_relative_to(repo) and not repo.is_relative_to(scratch) and not out.exists() and out.parent==scratch,'fresh private paths')
 s.need(re.fullmatch(r'[1-9][0-9]{0,19}',run_id) and re.fullmatch(r'[a-f0-9]{40}',commit) and os.environ.get('GITHUB_RUN_ID')==run_id and os.environ.get('GITHUB_SHA')==commit and s.git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual run/commit identity')
 oldmask=os.umask(0o077);ledger=Ledger();report=dict(schema=SCHEMA,run=run_id,commit=commit,status='blocked',phaseLedger=ledger.rows);deadline=time.monotonic()+TOTAL
 try:
  try:
   ledger.phase('toolchain');v,metal,files,audit=s.inputs(repo)
   s.need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==v.DEVELOPER,'exact Apple Silicon developer selection')
   raw=s.exact(repo,s.COLLECT,s.COLLECT_SHA);m=s.module(raw,repo/s.COLLECT,'e06_r1_compile_bounded')
   def command(label,args,seconds,allow_failure=False):
    left=deadline-time.monotonic();s.need(left>0,'compile deadline')
    p=m.bounded_run(args,timeout=min(seconds,left),check=False,capture_output=True,text=True);ledger.record(label,p)
    if not allow_failure:s.need(p.returncode==0,'actual '+label+' command failed')
    return p
   def output(label,args,seconds):return command(label,args,seconds).stdout.decode('utf-8','strict')
   s.need(output('xcode',['xcodebuild','-version'],30).strip()==v.XCODE,'exact Xcode27.3/27C47')
   developer=output('developer-realpath',[sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],30).removesuffix('\n');s.need(v.developer_valid(developer),'exact developer realpath')
   sdk=output('sdk-path',['xcrun','--sdk','iphonesimulator','--show-sdk-path'],30).removesuffix('\n');s.need(sdk_valid(v,sdk,developer),'exact iOS simulator SDK path')
   s.need(output('sdk-version',['xcrun','--sdk','iphonesimulator','--show-sdk-version'],30).removesuffix('\n')=='27.3','exact iOS simulator SDK version')
   s.need(v.swift_valid(output('swift-version',['xcrun','--sdk','iphonesimulator','swiftc','--version'],30).strip()),'actual Apple arm64 Swift')
   ledger.finish();ledger.phase('source');root=scratch/'build-source';derived=scratch/'derived';mapp=s.expected_map(repo)
   data=output('prepare',[sys.executable,'-I','-B',str(Path(__file__).resolve().parent/'scope.py'),'--repo',str(repo),'--out',str(root)],180)
   source=s.summary(mapp);s.need(data==s.canon(source).decode()+'\n','exact source stage output');s.source_guard(root,mapp);ledger.finish()
   ledger.phase('metal')
   def status(p):return metal.metal_status(p.returncode,p.stdout.decode('utf-8','strict'),p.stderr.decode('utf-8','strict'))
   p=command('metal-probe',metal.PROBE,45,True);state=status(p)
   if state=='missing':
    command('metal-install',metal.INSTALL,540);s.need(status(command('metal-post-install',metal.PROBE,45,True))=='ready','official Metal postprobe')
   else:s.need(state=='ready','unknown Metal state')
   probe=scratch/'probe.metal';probe.write_bytes(METAL_TEXT)
   command('metal-compile',['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator',str(probe),'-o',str(scratch/'probe.air')],60)
   command('metal-link',['xcrun','--sdk','iphonesimulator','metallib',str(scratch/'probe.air'),'-o',str(scratch/'probe.metallib')],60)
   metalsha=s.sha(s.regular(scratch/'probe.metallib'));ledger.rows[-1]['metalSHA256']=metalsha;ledger.finish()
   ledger.phase('generator');archive=scratch/'xcodegen.zip';dist=scratch/'xcodegen-dist'
   command('fetch',['/usr/bin/curl','--fail','--silent','--location','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','60000000','https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip','-o',str(archive)],95)
   s.need(s.sha(s.regular(archive,60000000))==XCODEGEN_SHA,'exact generator archive')
   command('unzip',['/usr/bin/ditto','-x','-k',str(archive),str(dist)],60)
   gen=dist/'xcodegen/bin/xcodegen';s.need((dist/'xcodegen/share/xcodegen/SettingPresets/Platforms/iOS.yml').is_file() and gen.is_file(),'exact generator layout')
   s.need(re.fullmatch(r'(?:Version: )?2\.46\.0',output('version',[str(gen),'--version'],30).strip()),'exact generator version')
   os.chdir(root)
   try:command('generate',[str(gen),'generate','--spec','project.yml'],90)
   finally:os.chdir(repo)
   s.source_guard(root,mapp,True);generated=s.generated(root,audit);ledger.rows[-1]['generatedSHA256']=s.sha(s.canon(generated));ledger.finish()
   ledger.phase('build');s.need(not derived.exists(),'fresh derived data');os.chdir(root)
   try:command('build',build_args(derived),1200)
   finally:os.chdir(repo)
   ledger.finish();ledger.phase('audit');s.source_guard(root,mapp,True)
   s.need(s.generated(root,audit)==generated,'generated source unchanged')
   lists=s.filelists(root,derived,mapp,files);artifacts=s.artifacts(derived)
   for k in ('app','share','runner','xctest'):
    binary=derived/artifacts['binaries'][k]['executable']
    s.need(output('arch-'+k,['xcrun','lipo','-archs',str(binary)],30).strip()=='arm64','compiled binary arm64')
   s.need(s.artifacts(derived)==artifacts,'compiled artifacts unchanged')
   record=dict(root=str(root),derived=str(derived),source=source,generated=generated,filelists=lists,artifacts=artifacts,metalSHA256=metalsha)
   ledger.rows[-1]['auditSHA256']=s.sha(s.canon(record));ledger.finish()
   ledger.phase('validate-result');s.need(time.monotonic()<deadline,'compile deadline')
   ledger.finish();report.update(status='complete',result=dict(scope=SCOPE,actualAppCompile=True,actualNativeTest=False,actualLayoutObservation=False,**record))
  except Exception as e:
   ledger.finish(e);report.update(blocker=type(e).__name__)
  data=s.canon(report);s.need(len(data)<=REPORT_LIMIT,'bounded private compile envelope')
  with out.open('xb') as f:f.write(data)
  return 0 if report['status']=='complete' else 1
 finally:os.chdir(repo);os.umask(oldmask)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args();raise SystemExit(run(a.repo,a.scratch,a.out,a.run,a.commit))
