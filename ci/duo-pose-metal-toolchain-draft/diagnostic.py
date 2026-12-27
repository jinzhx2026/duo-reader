"""Strict V4 private authenticated receipt replay; no native or product result."""
import argparse,hashlib,importlib.util,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('metal_runtime',HERE/'run.py');runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)
OLD='ci/duo-pose-afterboot-retry-draft/diagnostic.py';OLD_SHA='a2d8c48bb6ceab649621eaa2ca0626c373a59e8468493550baa63ba8b4420462'
V3_SHA='5a73f300c6fd43c177ce23bf9e74b6edc1b704dba929a278f29d70d3f4410c20'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def once(text,a,b):need(text.count(a)==1,'exact V3 receiver transform anchor');return text.replace(a,b,1)
def same(a,b):return json.dumps(a,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(b,sort_keys=True,separators=(',',':'),allow_nan=False)
def metal_ledger(report,records):
 """Verify complete/blocked Metal command prefix without inventing missing outcomes."""
 init=report.get('metalInitialStatus');post=report.get('metalPostStatus')
 installed=report.get('metalInstallAttempted');ready=report.get('metalReady')
 need(init in ('unknown','ready','missing') and post in ('unknown','ready','missing','not-needed') and type(installed) is bool and type(ready) is bool,'exact Metal report fields')
 names=[row.get('label') if 'label' in row else '@'+next(iter(row)) for row in records]
 need(all(type(n) is str for n in names),'invalid command ledger label')
 permitted=('metal-probe','metal-install','metal-post-install')
 indices=[i for i,n in enumerate(names) if n.startswith('metal-')]
 later=lambda n:n in ('@exactInvocation','@pose','summary','exact-tests') or n.startswith('pose-')
 if 'build' not in names:need(not any(later(n) for n in names),'post-build records without actual build')
 if not indices:
  need('build' not in names and init==post=='unknown' and not installed and not ready,'unproved Metal readiness/build')
  return []
 need(records and set(records[-1])=={'diagnostic'} and same(records[-1]['diagnostic'],report),'Metal report/log mismatch')
 start=indices[0];labels=[names[i] for i in indices]
 need(start>0 and names[start-1]=='xcodegen' and names.count('xcodegen')==1 and type(records[start-1]['code']) is int and records[start-1]['code']==0 and records[start-1]['argv']==['xcodegen','generate'],'Metal commands must follow exact successful XcodeGen')
 need(indices==list(range(start,start+len(indices))) and labels==list(permitted[:len(labels)]) and len(indices)<=3,'duplicate/reordered/unknown Metal command')
 rows=[records[i] for i in indices]
 for label,row in zip(labels,rows):
  need(set(row)=={'label','argv','code','stdout','stderr'} and row['argv']==(runtime.INSTALL if label=='metal-install' else runtime.PROBE) and type(row['code']) is int and 0<=row['code']<=255 and type(row['stdout']) is type(row['stderr']) is str and max(len(row['stdout'].encode()),len(row['stderr'].encode()))<=1<<20,'wrong exact Metal command/result')
 outcome=lambda row:runtime.metal_status(row['code'],row['stdout'],row['stderr'])
 need(outcome(rows[0])==init,'initial Metal probe/report mismatch')
 if init=='ready':
  need(labels==['metal-probe'] and not installed and post=='not-needed' and ready,'wrong ready Metal branch')
 elif init=='unknown':
  need(labels==['metal-probe'] and not installed and post=='unknown' and not ready,'unknown Metal result cannot authorize install/build')
 else:
  need(installed,'exact missing component must attempt one install')
  if len(rows)==1:need(post=='unknown' and not ready,'missing install outcome cannot be ready')
  elif rows[1]['code']!=0:need(len(rows)==2 and post=='unknown' and not ready,'failed install cannot probe/build')
  elif len(rows)==2:need(post=='unknown' and not ready,'missing post-install outcome cannot be ready')
  else:need(outcome(rows[2])==post and ready==(post=='ready'),'post-install Metal status mismatch')
 if 'build' in names:
  j=names.index('build');need(ready and names.count('build')==1 and j==indices[-1]+1,'build not immediately after proven Metal')
  code=records[j]['code'];need(type(code) is int,'invalid build outcome')
  if code!=0:need('blocker' in report and names[-1]=='@diagnostic' and j==len(names)-2,'failed build cannot reach pose')
 elif ready:need('blocker' in report and indices[-1]==len(names)-2,'Metal readiness without build must end blocked')
 if not ready:need('blocker' in report and names[-1]=='@diagnostic' and indices[-1]==len(names)-2,'unready Metal must end in blocker without later commands')
 return labels
def derive(v3text):
 need(sha(v3text.encode())==V3_SHA,'exact V3 receiver')
 x=once(v3text,"report.get('kind')=='duo-native-pose-mapping-afterboot-retry-v3'","report.get('kind')=='duo-native-pose-mapping-metal-toolchain-v4'")
 anchor="    if report.get('nativeHingeVerified') is not True or report.get('mappingObserved') is not True:"
 x=once(x,anchor,"    metal_labels=metal_ledger(report,rows_from_log(contents['run.log']));metal_offset=len(metal_labels)\n"+anchor)
 x=once(x,"'nativeHingeVerified':False,'mappingObserved':False,'productEvidence':False,'recordingAttempted':False}","'nativeHingeVerified':False,'mappingObserved':False,'productEvidence':False,'recordingAttempted':False,'metalReady':report['metalReady'],'metalInstallAttempted':report['metalInstallAttempted']}")
 anchor="    need('blocker' not in report and report.get('deviceCreated') is True,'false positive with blocker')"
 x=once(x,anchor,anchor+"\n    need(report.get('metalReady') is True and metal_labels in (['metal-probe'],['metal-probe','metal-install','metal-post-install']),'exact positive Metal readiness')")
 anchor="    names=[row.get('label') if 'label' in row else '@'+next(iter(row)).replace('exactInvocation','invocation') for row in records]"
 x=once(x,anchor,"    at=expect.index('build');expect[at:at]=metal_labels\n"+anchor)
 x=once(x,"type(row['code']) is int and row['code']==0 and type(row['stdout'])","type(row['code']) is int and (row['code']!=0 if row['label']=='metal-probe' and report['metalInstallAttempted'] else row['code']==0) and type(row['stdout'])")
 x=once(x,"records[14+offset+retry_offset]['exactInvocation']","records[14+offset+retry_offset+metal_offset]['exactInvocation']")
 x=once(x,"records[16+offset+retry_offset+2*i]['pose']","records[16+offset+retry_offset+metal_offset+2*i]['pose']")
 x=once(x,"'afterBootInventoryRetryAttempted':retried,'afterBootInventoryReady':True,","'afterBootInventoryRetryAttempted':retried,'afterBootInventoryReady':True,'metalReady':True,'metalInstallAttempted':report['metalInstallAttempted'],")
 return x
def load(repo):
 repo=Path(repo).resolve();ref=runtime.git(repo,'rev-parse','HEAD').decode().strip();runtime.load(repo)
 raw=runtime.exact(repo,ref,OLD,OLD_SHA);need(raw==runtime.git(repo,'show',runtime.FREEZE+':'+OLD),'exact frozen V3 receiver')
 d3=runtime.module(raw,repo/OLD,'v3_metal_receiver');d3.load(repo)
 d2=runtime.module(runtime.exact(repo,ref,d3.OLD,d3.OLD_SHA),repo/d3.OLD,'v2_metal_receiver')
 prior=runtime.exact(repo,ref,d2.OLD,d2.SHA);v3text=d3.derive(d2.derive(prior))
 m=types.ModuleType('duo_pose_metal_receiver');m.__file__=str(repo/d2.OLD)
 m.__dict__.update(runtime_state=d2.runtime.runtime_state,runtime_install_command=d2.runtime.INSTALL,timeout_row=d3.runtime.timeout_row,metal_ledger=metal_ledger)
 exec(compile(derive(v3text),m.__file__,'exec'),m.__dict__);return m
def classify(root,run,commit,repo):return load(repo).classify(root,run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
