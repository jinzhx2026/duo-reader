"""B10 independent exact setup and nested fail-only state replay."""
import argparse,math,re,types
from pathlib import Path
import invoke as i
ZIP_SHA='4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806'
PROBE=['xcrun','--sdk','iphonesimulator','metal','--version']
LINK=[PROBE,['xcrun','--no-cache','--sdk','iphonesimulator','metal','--version'],PROBE,['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator','../probe.metal','-o','../probe.air'],['xcrun','--sdk','iphonesimulator','metallib','../probe.air','-o','../probe.metallib']]
FETCH=['/usr/bin/curl','--fail','--silent','--location','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','60000000','https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip','-o','../xcodegen.zip']
INSTALL=[['/usr/bin/ditto','-x','-k','../xcodegen.zip','../xcodegen-dist'],['../xcodegen-dist/xcodegen/bin/xcodegen','--version']]
SHADER=b'#include <metal_stdlib>\nusing namespace metal;\nkernel void probe(device uint *v [[buffer(0)]]) { v[0]=1u; }\n'
def num(x):i.need(type(x) in (int,float) and math.isfinite(x),'invalid phase clock');return x
def ledger(report,complete):
 rows=report['setupLedger'];i.need(type(rows) is list and len(rows)<=len(i.SETUP),'setup phase cap');names=[];last=None
 for row in rows:
  i.need(type(row) is dict and {'phase','start','end','status'}<=set(row)<={'phase','start','end','status','error'} and row['status'] in ('ok','error'),'setup ledger shape');a,z=num(row['start']),num(row['end']);i.need(a<=z and (last is None or last<=a),'setup phase order');last=z;names.append(row['phase'])
  if 'error' in row:
   err=row['error'];i.need(row['status']=='error' and type(err) is dict and {'type','detail'}<=set(err)<={'type','detail','returnCode','timeoutSeconds'} and type(err['type']) is type(err['detail']) is str and 0<len(err['type'])<=120 and len(err['detail'])<=512,'bounded private setup error')
 i.need(tuple(names)==i.SETUP[:len(names)],'exact setup phase prefix')
 if complete:i.need(tuple(names)==i.SETUP and all(x['status']=='ok' for x in rows),'all actual setup phases required')
 commands=report['setupCommands'];i.need(type(commands) is list and len(commands)<=16,'setup command bound');last=-1
 for x in commands:
  i.need(type(x) is dict and set(x)=={'phase','label','argv','code','stdout','stderr'} and x['phase'] in names and type(x['label']) is str and type(x['code']) is int and type(x['argv']) is list and all(type(a) is str for a in x['argv']) and type(x['stdout']) is type(x['stderr']) is str and max(len(x['stdout'].encode()),len(x['stderr'].encode()))<=128<<10,'bounded exact setup command');order=names.index(x['phase']);i.need(order>=last,'setup command order');last=order
 return commands
def verify_setup(report,mods):
 complete=report.get('diagnosticCompleted') is True;rows=ledger(report,complete)
 if not complete:return
 _,sr,_,c,metal,v,h=mods
 def group(phase):return [x for x in rows if x['phase']==phase]
 def fixed(phase,argv):
  g=group(phase);i.need([x['argv'] for x in g]==argv and all(x['label']=='setup-command' and x['code']==0 for x in g),'exact successful '+phase+' commands');return g
 x=fixed('xcode',[['uname','-m'],['xcodebuild','-version'],['xcrun','--sdk','iphonesimulator','--show-sdk-version']]);i.need([x[0]['stdout'].strip(),x[1]['stdout'].strip(),x[2]['stdout'].strip()]==['arm64','Xcode 27.3\nBuild version 27C47','27.3'],'exact installed Xcode/SDK')
 m=group('metal');i.need(bool(m),'missing Metal probe');status=lambda x:metal.metal_status(x['code'],x['stdout'],x['stderr']);first=status(m[0]);i.need(m[0]['argv']==PROBE and m[0]['label']=='metal-probe','exact initial Metal probe')
 if first=='ready':i.need(len(m)==1,'unnecessary Metal install');want=dict(metalInitialStatus='ready',metalInstallAttempted=False,metalPostStatus='not-needed',metalReady=True)
 else:
  i.need(first=='missing' and len(m)==3 and m[1]['argv']==['xcodebuild','-downloadComponent','MetalToolchain'] and m[1]['label']=='metal-install' and m[1]['code']==0 and m[2]['argv']==PROBE and m[2]['label']=='metal-post-install' and status(m[2])=='ready','one exact missing-component recovery');want=dict(metalInitialStatus='missing',metalInstallAttempted=True,metalPostStatus='ready',metalReady=True)
 i.need(report['metalReport']==want,'actual Metal status claims mismatch')
 link=fixed('metal-link',LINK);i.need(all(status(x)=='ready' for x in link[:3]),'actual Metal version changed');proof=report['linkProof'];i.need(set(proof)=={'probe.metal','probe.air','probe.metallib'} and sr.unblob(proof['probe.metal'],1<<20)==SHADER,'exact minimal shader source');sr.unblob(proof['probe.air'],1<<20);sr.unblob(proof['probe.metallib'],1<<20)
 fixed('generator-fetch',[FETCH]);g=fixed('generator-install',INSTALL);i.need(report['generatorArchiveSHA256']==ZIP_SHA and re.fullmatch(r'(?:Version: )?2\.46\.0',g[-1]['stdout'].strip()),'exact XcodeGen archive/version')
def replay(repo,contents):
 mods=i.modules(repo);life,sr,rec,*_=mods;r=rec.p.git(repo,'rev-parse','HEAD').decode().strip();obj=__import__('json').loads(contents['checks.json'],object_pairs_hook=life.modules(repo,r)[2].pairs)
 i.need(type(obj) is dict and obj.get('kind')==i.KIND and obj.get('scope')==i.SCOPE and all(obj.get(k) is False for k in ('productEvidence','recordingAttempted','opticalEvidence','physicalDeviceEvidence','systemSettingChanged')),'outer diagnostic-only scope');verify_setup(obj,mods)
 if obj.get('diagnosticCompleted') is not True:return dict(classification='blocked-or-incomplete-no-b10-phone-proof',productEvidence=False,recordingAttempted=False,opticalEvidence=False)
 i.need(not {'blocker','outerError','setupLogTail'}&set(obj) and type(obj.get('native')) is dict and obj['native'].get('diagnosticCompleted') is True,'actual nested diagnostic incomplete')
 nested=dict(contents,**{'checks.json':rec.p.canon(obj['native'])});result=rec.replay(repo,nested);i.need(result['classification']=='phone-cover-00-01-policy-observed-cleanup-confirmed' and result['opticalEvidence'] is False,'actual native diagnostic not complete');return dict(result,toolchainPrerequisiteVerified=True,metalCompilerLinkVerified=True)
def classify(root,run,commit,repo):
 repo=Path(repo).resolve();i.need(i.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact activation checkout');_,_,rec,*_=i.modules(repo);p=rec.p;raw=p.pinned(repo,commit,rec.OLD,rec.OLD_SHA);m=types.ModuleType('b10_outer_authenticated');m.__file__=str(repo/rec.OLD);exec(compile(raw,m.__file__,'exec'),m.__dict__);return replay(repo,m.authenticated(root,run,commit))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--authenticated-proof',type=Path,required=True);a.add_argument('--run',required=True);a.add_argument('--commit',required=True);a.add_argument('--repo',type=Path,required=True);v=a.parse_args();print(i.canon(classify(v.authenticated_proof,v.run,v.commit,v.repo)).decode())
