"""One app/donor exact runtime compiler path; prefix from frozen migration lifecycle."""
import os,re,sys
from pathlib import Path
import support as s
def execute_build(repo,root,out,mods,lease,manifest,buildlog):
 pre,contract,b,h,life,r,scope,v,metal,fl,audit,collector,host=mods
 def command(label,args,timeout=60,cwd=None,allow=False):
  prior=Path.cwd()
  try:
   if cwd is not None:os.chdir(cwd)
   p=collector.bounded_run(args,timeout=timeout,check=False,capture_output=True,text=True)
  finally:os.chdir(prior)
  buildlog.append(dict(label=label,argv=args,cwd=str(cwd) if cwd else None,rc=p.returncode,stdout=life.stream(p.stdout),stderr=life.stream(p.stderr)))
  if not allow:h.need(p.returncode==0,'actual build/tool command failed')
  return p
 def output(label,args,timeout=60,cwd=None):return command(label,args,timeout,cwd).stdout.decode('utf8','strict').strip()
 h.need(os.environ.get('DEVELOPER_DIR')==v.DEVELOPER and output('xcode',['xcodebuild','-version'])==v.XCODE,'exact selected Xcode27.3')
 developer=output('developer',[sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER])
 sdk=output('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-path'])
 h.need(v.developer_valid(developer) and sdk==developer+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and output('sdk-version',['xcrun','--sdk','iphonesimulator','--show-sdk-version'])=='27.3','exact iOS SDK')
 h.need(v.swift_valid(output('swift-version',['xcrun','--sdk','iphonesimulator','swiftc','--version'])),'actual Apple arm64 Swift')
 runtimes=h.obj(output('runtimes',[*h.SIM,'list','runtimes','-j']))['runtimes'];hits=[r for r in runtimes if r.get('identifier')==h.RT];h.need(len(hits)==1 and hits[0].get('isAvailable') is True and hits[0].get('version')=='27.3' and hits[0].get('buildversion')=='24C64','exact available runtime; no download')
 # One exact missing-component install only; no generic retry.
 def status(p):return metal.metal_status(p.returncode,p.stdout.decode('utf8','strict'),p.stderr.decode('utf8','strict'))
 state=status(command('metal-probe',metal.PROBE,45,allow=True))
 if state=='missing':
  command('metal-install',metal.INSTALL,540);h.need(status(command('metal-post-install',metal.PROBE,45,allow=True))=='ready','actual Metal postprobe')
 else:h.need(state=='ready','unknown Metal state')
 probe=out/'probe.metal';probe.write_text('#include <metal_stdlib>\nusing namespace metal;\nkernel void probe(device uint *v [[buffer(0)]]) { v[0]=1u; }\n')
 command('metal-compile',['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator',str(probe),'-o',str(out/'probe.air')],60)
 command('metal-link',['xcrun','--sdk','iphonesimulator','metallib',str(out/'probe.air'),'-o',str(out/'probe.metallib')],60);scope.regular(out/'probe.metallib')
 zipfile=out/'xcodegen.zip';dist=out/'xcodegen-dist'
 command('generator-fetch',['/usr/bin/curl','--fail','--silent','--location','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','60000000','https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip','-o',str(zipfile)],95)
 h.need(b.sha(scope.regular(zipfile,60000000))==life.XCODEGEN_SHA,'exact generator archive')
 command('generator-unzip',['/usr/bin/ditto','-x','-k',str(zipfile),str(dist)],60);gen=dist/'xcodegen/bin/xcodegen';h.need(gen.is_file() and re.fullmatch(r'(?:Version: )?2\.46\.0',output('generator-version',[str(gen),'--version'])),'exact XcodeGen')
 folder=root/'app';scope.source_guard(folder,manifest['app']);command('generate-app',[str(gen),'generate','--spec','project.yml'],90,folder)
 scope.source_guard(folder,manifest['app'],True);before=scope.generated(folder,audit);command('build-app',b.build_args(folder,lease.udid),1200,folder)
 scope.source_guard(folder,manifest['app'],True);h.need(scope.generated(folder,audit)==before,'actual generated source drift')
 derived=folder/'build';lists=scope.filelists(folder,derived,manifest['app'],fl);art=scope.artifacts(derived)
 for k,x in art['binaries'].items():h.need(output('arch-app-'+k,['xcrun','lipo','-archs',str(derived/x['executable'])])=='arm64','actual app target binary arch')
 app=dict(root=str(folder),derived=str(derived),generated=before,filelists=lists,artifacts=art)
 s.donor_guard(root,manifest,scope);folder=root/'donor';command('generate-donor',[str(gen),'generate','--spec','project.yml'],90,folder)
 command('build-donor',b.build_args(folder,lease.udid,True),600,folder);path,pin=b.donor_artifact(folder,s.DONOR,scope)
 h.need(output('arch-donor',['xcrun','lipo','-archs',str(path/'OrbitCourier')])=='arm64','actual donor arch')
 s.donor_guard(root,manifest,scope)
 return app,dict(root=str(folder),app=str(path),**pin)
