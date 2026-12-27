"""Independent encrypted E06 R1 diagnostic compile-only receipt replay."""
import argparse,base64,json,math,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import scope as s,invoke as i
OLD='ci/combined39-b-early-receiver-draft/verify.py';SHA='d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b'
def dig(v):return type(v) is str and re.fullmatch(r'[a-f0-9]{64}',v) is not None
def clock(v):s.need(type(v) in (int,float) and math.isfinite(v) and v>=0,'finite monotonic clock');return v
def stream(x):
 s.need(type(x) is dict and set(x)=={'bytes','sha256','tail','tailSHA256','tailBytes'},'exact private stream shape')
 n=x['bytes'];t=x['tailBytes']
 s.need(type(n) is int and 0<=n<=i.STREAM_LIMIT and type(t) is int and t==min(n,i.TAIL) and dig(x['sha256']) and dig(x['tailSHA256']) and type(x['tail']) is str and len(x['tail'])==4*((t+2)//3),'bounded stream facts')
 raw=base64.b64decode(x['tail'],validate=True)
 s.need(len(raw)==t and s.sha(raw)==x['tailSHA256'] and (n!=t or s.sha(raw)==x['sha256']),'actual stream/tail digest')
 return raw if n==t else None
def text(c,key='stdout'):
 raw=stream(c[key]);s.need(raw is not None,'exact short command output not truncated');return raw.decode('utf-8','strict')
def metal_gate(commands,ok,metal):
 if not commands:return
 first=commands[0];state=metal.metal_status(first['returnCode'],text(first),text(first,'stderr'))
 labels=tuple(x['label'] for x in commands)
 if state=='ready':
  expected=('metal-probe','metal-compile','metal-link')
  s.need(labels==expected[:len(labels)] and first['returnCode']==0,'ready Metal branch only')
 elif state=='missing':
  expected=('metal-probe','metal-install','metal-post-install','metal-compile','metal-link')
  s.need(labels==expected[:len(labels)],'exact one missing Metal branch')
  if len(commands)>=3:s.need(commands[1]['returnCode']==0,'failed install cannot continue')
  if len(commands)>=4:s.need(metal.metal_status(commands[2]['returnCode'],text(commands[2]),text(commands[2],'stderr'))=='ready','actual post-install ready')
  if ok:s.need(len(commands)==5 and metal.metal_status(commands[2]['returnCode'],text(commands[2]),text(commands[2],'stderr'))=='ready','complete Metal readiness')
 else:s.need(not ok and labels==('metal-probe',),'unknown Metal blocks')
 if ok:s.need(labels==expected,'complete Metal compile/link branch')
 for j,row in enumerate(commands):
  if j==0 and state=='missing':continue
  s.need(row['returnCode']==0 or not ok and j==len(commands)-1,'failed actual Metal command terminal')
def ledger(rows,complete,tools,expected_source):
 v,metal,_,_=tools;s.need(type(rows) is list and len(rows)<=len(i.PHASES),'bounded phase ledger')
 names=[];first=end=None;facts={}
 for row in rows:
  nameset={'phase','start','end','status','commands'}
  s.need(type(row) is dict and nameset<=set(row)<=nameset|{'error','metalSHA256','generatedSHA256','auditSHA256'},'exact phase shape')
  n=row['phase'];s.need(type(n) is str and n==i.PHASES[len(names)],'ordered actual phase prefix');names.append(n)
  a,z=clock(row['start']),clock(row['end']);s.need(a<=z and (end is None or end<=a),'ordered phase clocks');end=z
  if first is None:first=a
  ok=row['status']=='ok';s.need(row['status'] in ('ok','error'),'phase status')
  if not ok:
   e=row.get('error');s.need(type(e) is dict and set(e)=={'type','detail'} and type(e['type']) is str and 0<len(e['type'])<=120 and type(e['detail']) is str and len(e['detail'])<=1000,'bounded private phase error')
  else:s.need('error' not in row,'successful phase has no error')
  c=row['commands'];s.need(type(c) is list and len(c)<=max(map(len,i.COMMANDS[n])),'bounded command prefix')
  labels=[]
  for j,cmd in enumerate(c):
   s.need(type(cmd) is dict and set(cmd)=={'label','returnCode','stdout','stderr'} and type(cmd['returnCode']) is int,'exact actual command/exit')
   labels.append(cmd['label']);stream(cmd['stdout']);stream(cmd['stderr'])
   if n!='metal':s.need(cmd['returnCode']==0 or not ok and j==len(c)-1,'failed actual command terminal')
  labels=tuple(labels);s.need(any(labels==xs[:len(labels)] for xs in i.COMMANDS[n]),'ordered command prefix')
  if n=='metal':metal_gate(c,ok,metal)
  extra={'metal':'metalSHA256','generator':'generatedSHA256','audit':'auditSHA256'}.get(n)
  if ok:
   s.need(labels in i.COMMANDS[n],'complete actual phase command inventory')
   if extra:s.need(dig(row.get(extra)),'actual phase proof digest');facts[extra]=row[extra]
   s.need(set(row)==nameset|({extra} if extra else set()),'exact successful phase extras')
   if n=='toolchain':
    developer=text(c[1]).removesuffix('\n')
    s.need(text(c[0]).strip()==v.XCODE and i.sdk_valid(v,text(c[2]).removesuffix('\n'),developer) and text(c[3]).removesuffix('\n')=='27.3' and v.swift_valid(text(c[4]).strip()),'actual exact Xcode/iOS SDK path/version/Swift')
   if n=='source':s.need(text(c[0])==s.canon(expected_source).decode()+'\n','exact actual source stage')
   if n=='generator':s.need(re.fullmatch(r'(?:Version: )?2\.46\.0',text(c[2]).strip()),'actual generator version')
   if n=='audit':s.need(all(text(x).strip()=='arm64' for x in c),'all actual binaries arm64')
  else:s.need(set(row)==nameset|{'error'},'no validated proof on failed phase')
 if complete:s.need(tuple(names)==i.PHASES and all(r['status']=='ok' for r in rows) and end-first<=i.TOTAL and set(facts)=={'metalSHA256','generatedSHA256','auditSHA256'},'actual complete compile phases')
 elif rows:s.need(all(r['status']=='ok' for r in rows[:-1]) and rows[-1]['status']=='error','blocked prefix only')
 return facts
def parse(raw,run,commit,repo,expected_status):
 s.need(re.fullmatch(r'[1-9][0-9]{0,19}',run) and re.fullmatch(r'[a-f0-9]{40}',commit) and type(raw) is bytes and 0<len(raw)<=i.REPORT_LIMIT,'exact receipt identity/bound')
 repo=Path(repo).resolve();s.need(s.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact activation checkout')
 tools=s.inputs(repo);m=s.expected_map(repo);source=s.summary(m)
 v=json.loads(raw,object_pairs_hook=s.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
 s.need(type(v) is dict and {'schema','run','commit','status','phaseLedger'}<=set(v) and s.canon(v)==raw and (v['schema'],v['run'],v['commit'])==(i.SCHEMA,run,commit),'exact canonical private envelope')
 s.need(expected_status in ('complete','blocked') and v['status']==expected_status,'public/private status match')
 complete=v['status']=='complete';facts=ledger(v['phaseLedger'],complete,tools,source)
 if not complete:
  s.need(set(v)=={'schema','run','commit','status','phaseLedger','blocker'} and type(v['blocker']) is str and 0<len(v['blocker'])<=120,'blocked no result')
  if v['phaseLedger']:s.need(v['blocker']==v['phaseLedger'][-1]['error']['type'],'blocked error identity')
  else:s.need(v['blocker']=='UnexpectedInvocationExit','outer fallback only')
  return dict(classification='blocked-no-complete-E06-R1-diagnostic-compile-result',complete=False,actualAppCompile=False,actualLayoutObservation=False,lastPhase=v['phaseLedger'][-1]['phase'] if v['phaseLedger'] else None,blocker=v['blocker'])
 r=v['result'];s.need(set(v)=={'schema','run','commit','status','phaseLedger','result'} and type(r) is dict and set(r)=={'scope','actualAppCompile','actualNativeTest','actualLayoutObservation','root','derived','source','generated','filelists','artifacts','metalSHA256'},'exact complete envelope')
 s.need(r['scope']==i.SCOPE and r['actualAppCompile'] is True and r['actualNativeTest'] is False and r['actualLayoutObservation'] is False and r['source']==source and r['metalSHA256']==facts['metalSHA256'],'actual exact compile-only result')
 root=Path(r['root']);derived=Path(r['derived'])
 s.need(root.is_absolute() and derived.is_absolute() and '..' not in root.parts and '..' not in derived.parts and root.parent==derived.parent and root.name=='build-source' and derived.name=='derived','exact private paired build roots')
 s.validate_generated(r['generated'],tools[3]);s.validate_lists(r['filelists'],root,derived,m,tools[2]);s.validate_artifacts(r['artifacts'],derived)
 s.need(s.sha(s.canon(r['generated']))==facts['generatedSHA256'],'actual generated source unchanged')
 record={k:v for k,v in r.items() if k not in ('scope','actualAppCompile','actualNativeTest','actualLayoutObservation')}
 s.need(s.sha(s.canon(record))==facts['auditSHA256'],'actual complete audit digest')
 return dict(classification='complete-E06-R1-diagnostic-app-share-xct-compile-only',complete=True,actualAppCompile=True,actualNativeTest=False,actualLayoutObservation=False,binarySHA256={k:x['binarySHA256'] for k,x in r['artifacts']['binaries'].items()},targetSources=source['targetSources'],sourceMapSHA256=source['sourceMapSHA256'])
def receiver(repo):
 raw=s.exact(repo,OLD,SHA);m=types.ModuleType('e06_r1_compile_zip_cipher_receiver');m.__file__=str(repo/OLD);prior=sys.modules.get(m.__name__);sys.modules[m.__name__]=m
 try:exec(compile(raw,m.__file__,'exec'),m.__dict__)
 finally:
  if prior is None:sys.modules.pop(m.__name__,None)
  else:sys.modules[m.__name__]=prior
 return m
def verify(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age,expected_status):
 repo=Path(repo).resolve();s.need(s.git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual activation checkout')
 folder=repo/'ci/e06-r1-compile-only-draft'
 s.need(HERE==folder and Path(i.__file__).resolve()==folder/'invoke.py' and Path(s.__file__).resolve()==folder/'scope.py','receipt must execute tracked activation modules')
 for n in ('scope.py','invoke.py','receipt.py'):
  raw=s.regular(folder/n);s.need(raw==s.git(repo,'show',commit+':ci/e06-r1-compile-only-draft/'+n),'actual activation receiver code')
 m=receiver(repo)
 with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
  m.zip_cipher(zip_path,zip_sha,cipher_sha,cipher);cipher.seek(0,2);s.need(0<cipher.tell()<=i.REPORT_LIMIT+(1<<20),'bounded compile ciphertext');cipher.seek(0)
  p=sp.run([age,'--decrypt','-i',str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
  s.need(p.returncode==0 and 0<plain.tell()<=i.REPORT_LIMIT,'actual age authentication/bound failed')
  plain.seek(0);return parse(plain.read(i.REPORT_LIMIT+1),run,commit,repo,expected_status)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('zip',type=Path);p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--identity',type=Path,required=True);p.add_argument('--age',required=True);p.add_argument('--status',choices=('complete','blocked'),required=True);a=p.parse_args()
 try:r=verify(a.zip,a.zip_sha,a.cipher_sha,a.run,a.commit,a.repo,a.identity,a.age,a.status)
 except Exception:print('E06 R1 PRIVATE DIAGNOSTIC COMPILE RECEIPT REJECTED');raise SystemExit(1)
 print(s.canon(r).decode())
