"""Same private migration receipt, additive exact pre-create phase evidence."""
import argparse,math,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import support as s,preflight as p,diagnostic
DIR='ci/f02-f03-migration-preflight-v2-draft';OLD='ci/combined39-b-early-receiver-draft/verify.py';SHA='d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b'
def clock(x):s.need(type(x) in (int,float) and math.isfinite(x) and x>=0,'finite monotonic private evidence');return x
def valid_error(e):return type(e) is dict and set(e)=={'type','detail'} and type(e['type']) is str and 0<len(e['type'])<=120 and type(e['detail']) is str and len(e['detail'])<=500
def runtime_observation(raw,h):
 try:
  rows=h.obj(raw)['runtimes'];s.need(type(rows) is list and all(type(x) is dict for x in rows),'runtime array')
  hits=[r for r in rows if r.get('identifier')==h.RT]
  if not hits:return 'exact-runtime-absent'
  if len(hits)!=1:return 'exact-runtime-ambiguous'
  x=hits[0]
  if x.get('isAvailable') is not True:return 'exact-runtime-unavailable'
  if x.get('version')!='27.3' or x.get('buildversion')!='24C64':return 'exact-runtime-version-build-mismatch'
  return 'exact-runtime-available'
 except Exception:return 'runtime-inventory-unparseable'
def validate_ledger(report,mods,b,h):
 rows=report.get('setupLedger');complete=report.get('diagnosticCompleted') is True
 if rows is None:
  s.need(not complete and report.get('blocker')=='UnexpectedInvocationExit','outer fallback only without setup evidence');return dict(blockedStage='outer-invocation',runtimeObservation='not-observed')
 s.need(type(rows) is list and 2<=len(rows)<=len(p.PHASES),'exact bounded phase evidence')
 names=[x['phase'] for x in rows];first=names.index('cleanup');s.need(names[:first]==list(p.PHASES[:first]) and names[first:] in (['cleanup'],['cleanup','replay']),'ordered setup prefix and strict cleanup')
 if complete:s.need(names==list(p.PHASES) and all(x['status']=='ok' for x in rows),'all actual setup/cleanup/replay completed')
 else:s.need(any(x['status']=='error' for x in rows),'blocked phase evidence required')
 prior=None;fail=None;observed='not-observed'
 pre,c,scope,v,metal,fl,audit,collector,host=mods
 for row in rows:
  s.need(type(row) is dict and {'phase','start','end','status','commands'}<=set(row)<={'phase','start','end','status','commands','error'},'exact setup phase shape')
  a,z=clock(row['start']),clock(row['end']);s.need(a<=z and (prior is None or prior<=a),'actual monotonic phase order');prior=z
  status=row['status'];s.need(status in ('ok','error'),'actual phase status')
  if status=='error':
   s.need(valid_error(row.get('error')),'bounded private phase error')
   if fail is None:fail=row
  else:s.need('error' not in row,'no error in successful phase')
  phase=row['phase'];commands=row['commands'];s.need(type(commands) is list and len(commands)<=8,'bounded phase commands')
  expected=()
  if phase=='pre-create-toolchain-runtime':expected=('xcode','developer','sdk','sdk-version','swift-version','runtimes')
  elif phase=='lease-create':expected=('lease-list','lease-create','lease-list')
  s.need([x['label'] for x in commands]==list(expected[:len(commands)]) and (status!='ok' or len(commands)==len(expected)),'actual exact command prefix')
  previous=a;outputs={}
  for idx,x in enumerate(commands):
   base={'label','argv','start','end'};s.need(set(x)==base|{'rc','stdout','stderr'} or set(x)==base|{'error'},'exact setup command evidence')
   aa,zz=clock(x['start']),clock(x['end']);s.need(previous<=aa<=zz<=z,'actual bounded command chronology');previous=zz
   label=x['label'];argv=x['argv'];s.need(type(argv) is list and all(type(z) is str and 0<len(z)<=4096 for z in argv),'bounded actual argv')
   fixed={'xcode':['xcodebuild','-version'],'sdk':['xcrun','--sdk','iphonesimulator','--show-sdk-path'],'sdk-version':['xcrun','--sdk','iphonesimulator','--show-sdk-version'],'swift-version':['xcrun','--sdk','iphonesimulator','swiftc','--version'],'runtimes':[*h.SIM,'list','runtimes','-j'],'lease-list':[*h.SIM,'list','devices','-j']}
   if label=='developer':s.need(len(argv)==6 and Path(argv[0]).is_absolute() and argv[1:]==['-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],'exact selected developer command')
   elif label=='lease-create':
    s.need(len(argv)==6 and argv[:3]==[*h.SIM,'create'] and argv[3].startswith(h.PREFIX) and argv[4:]==[h.TYPE,h.RT],'exact lease create argv')
   else:s.need(argv==fixed[label],'exact actual pre-create command')
   if 'error' in x:s.need(status=='error' and idx==len(commands)-1 and valid_error(x['error']),'actual command failure terminates phase');continue
   out=h.unblob(x['stdout'],1<<20);h.unblob(x['stderr'],1<<20)
   s.need(type(x['rc']) is int and (x['rc']==0 or status=='error' and idx==len(commands)-1),'actual command rc')
   if x['rc']==0:outputs[label]=out
   if label=='runtimes':observed=runtime_observation(out,h) if x['rc']==0 else 'runtime-command-failed'
  if phase=='pre-create-toolchain-runtime' and status=='ok':
   dev=outputs['developer'].decode().strip()
   s.need(outputs['xcode'].decode().strip()==v.XCODE and v.developer_valid(dev) and outputs['sdk'].decode().strip()==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and outputs['sdk-version'].decode().strip()=='27.3' and v.swift_valid(outputs['swift-version'].decode().strip()) and p.runtime(outputs['runtimes'],h),'exact actual pre-create runtime/toolchain')
  if phase=='lease-create' and status=='ok':
   s.need(len(commands)==3 and observed=='exact-runtime-available','actual pre-create runtime required')
   before=h.unblob(commands[0]['stdout']);created=h.unblob(commands[2]['stdout']);u=h.uid(outputs['lease-create'].decode().strip())
   prior_rows=h.inventory(before,collector);rt,r=h.inventory(created,collector)[u.lower()]
   s.need(u.lower() not in prior_rows and rt==h.RT and r['name']==commands[1]['argv'][3] and r['deviceTypeIdentifier']==h.TYPE and r['state']=='Shutdown' and r['isAvailable'] is True,'exact actual fresh lease create observation')
   if complete:s.need(before==h.unblob(report['preflight']['before']) and created==h.unblob(report['preflight']['created']) and u==report['device'],'exact same original lifecycle inventory bytes')
 return dict(blockedStage=None if fail is None else fail['phase'],blockerDetail=None if fail is None else fail['error']['detail'],runtimeObservation=observed)
def parse(raw,run,commit,repo):
 repo=Path(repo).resolve();b,h,life,old=s.modules(repo)
 s.need(type(raw) is bytes and 0<len(raw)<=8<<20 and re.fullmatch('[1-9][0-9]{0,19}',run) and re.fullmatch('[a-f0-9]{40}',commit) and s.git(repo,'rev-parse','HEAD').decode().strip()==commit,'bounded exact activation')
 r=h.obj(raw);s.need(b.canon(r)==raw and (r.get('schema'),r.get('run'),r.get('commit'))==(life.SCHEMA,run,commit),'canonical exact original schema')
 evidence=validate_ledger(r,b.modules(repo),b,h);result=old.replay(repo,r)
 return {**result,'preCreateEvidence':evidence}
def verify(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age):
 repo=Path(repo).resolve();s.need(HERE==repo/DIR,'actual tracked successor receiver')
 for m in (s,p,diagnostic,sys.modules[__name__]):
  path=Path(m.__file__).resolve();s.need(path.parent==HERE and path.is_file() and path.stat().st_nlink==1 and path.read_bytes()==s.git(repo,'show',commit+':'+DIR+'/'+path.name),'exact tracked successor receiver bytes')
 raw=s.exact(repo,OLD,SHA,commit);m=types.ModuleType('f23m_v2_cipher');m.__file__=str(repo/OLD);prior=sys.modules.get(m.__name__);sys.modules[m.__name__]=m
 try:exec(compile(raw,m.__file__,'exec'),m.__dict__)
 finally:
  if prior is None:sys.modules.pop(m.__name__,None)
  else:sys.modules[m.__name__]=prior
 with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
  m.zip_cipher(zip_path,zip_sha,cipher_sha,cipher);cipher.seek(0,2);s.need(0<cipher.tell()<=9<<20,'bounded original private ciphertext');cipher.seek(0)
  result=sp.run([age,'--decrypt','-i',str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
  s.need(result.returncode==0 and 0<plain.tell()<=8<<20,'actual age authentication');plain.seek(0);return parse(plain.read((8<<20)+1),run,commit,repo)
if __name__=='__main__':
 import json
 a=argparse.ArgumentParser();a.add_argument('zip',type=Path);a.add_argument('--zip-sha',required=True);a.add_argument('--cipher-sha',required=True);a.add_argument('--run',required=True);a.add_argument('--commit',required=True);a.add_argument('--repo',type=Path,required=True);a.add_argument('--identity',type=Path,required=True);a.add_argument('--age',required=True);v=a.parse_args()
 try:print(json.dumps(verify(v.zip,v.zip_sha,v.cipher_sha,v.run,v.commit,v.repo,v.identity,v.age),sort_keys=True,separators=(',',':')))
 except Exception:print('F02 F03 PRIVATE MIGRATION V2 RECEIPT REJECTED');raise SystemExit(1)
