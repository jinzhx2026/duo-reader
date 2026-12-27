"""Independent private authenticated D04 extracted-host receipt."""
import argparse,base64,json,math,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import invoke as i
OLD='ci/combined39-b-early-receiver-draft/verify.py';SHA='d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b'
def dig(v):return type(v) is str and re.fullmatch(r'[a-f0-9]{64}',v) is not None
def clock(v):i.need(type(v) in (int,float) and math.isfinite(v) and v>=0,'finite monotonic clock');return v
def stream(s):
 i.need(type(s) is dict and set(s)=={'bytes','sha256','tail','tailSHA256','tailBytes'},'exact stream shape')
 n=s['bytes'];t=s['tailBytes']
 i.need(type(n) is int and 0<=n<=i.STREAM_LIMIT and type(t) is int and t==min(n,i.TAIL) and dig(s['sha256']) and dig(s['tailSHA256']) and type(s['tail']) is str and len(s['tail'])==4*((t+2)//3),'bounded stream facts')
 raw=base64.b64decode(s['tail'],validate=True)
 i.need(len(raw)==t and i.sha(raw)==s['tailSHA256'] and (n!=t or i.sha(raw)==s['sha256']),'actual stream/tail digest')
 return raw if n==t else None
def complete_stdout(c):
 raw=stream(c['stdout']);i.need(raw is not None,'short output entirely retained');return raw.decode('utf-8','strict')
def verify_ledger(rows,complete,v):
 i.need(type(rows) is list and len(rows)<=len(i.PHASES),'bounded ordered phase ledger')
 binary=None;names=[];end=None;first=None
 for row in rows:
  i.need(type(row) is dict and {'phase','start','end','status','commands'}<=set(row)<={'phase','start','end','status','commands','error','binarySHA256','privateTempRootEmpty'},'exact phase shape')
  n=row['phase'];i.need(type(n) is str and len(names)<len(i.PHASES) and n==i.PHASES[len(names)],'actual phase prefix');names.append(n)
  a,z=clock(row['start']),clock(row['end']);i.need(a<=z and (end is None or end<=a),'ordered monotonic clock');end=z
  if first is None:first=a
  status=row['status'];i.need(status in ('ok','error'),'actual phase status')
  if status=='error':
   e=row.get('error');i.need(type(e) is dict and set(e)=={'type','detail'} and type(e['type']) is str and 0<len(e['type'])<=120 and type(e['detail']) is str and len(e['detail'])<=1000,'bounded private phase error')
  else:i.need('error' not in row,'successful phase has no error')
  commands=row['commands'];expected=i.COMMANDS[n]
  i.need(type(commands) is list and len(commands)<=len(expected),'actual command prefix')
  for k,c in enumerate(commands):
   i.need(type(c) is dict and set(c)=={'label','returnCode','stdout','stderr'} and c['label']==expected[k] and type(c['returnCode']) is int,'exact command/exit')
   stream(c['stdout']);stream(c['stderr'])
   i.need(c['returnCode']==0 or status=='error' and k==len(commands)-1,'failed actual command terminates phase')
  if status=='ok':
   i.need(len(commands)==len(expected) and all(c['returnCode']==0 for c in commands),'all actual phase commands succeeded')
   if n=='toolchain':
    i.need(complete_stdout(commands[0]).strip()==v.XCODE,'exact actual Xcode')
    developer=complete_stdout(commands[1]).removesuffix('\n')
    i.need(v.sdk_valid(complete_stdout(commands[2]).removesuffix('\n'),developer) and complete_stdout(commands[3]).removesuffix('\n')==v.SDK_VERSION and v.swift_valid(complete_stdout(commands[4]).strip()) and i.uid_valid(complete_stdout(commands[5]).removesuffix('\n')),'actual selected realpath/macOS SDK/Swift/nonroot identity')
   if n=='source':i.need(complete_stdout(commands[0])==i.canon(i.provenance()).decode()+'\n','actual exact extraction')
   if n=='compile':
    binary=row.get('binarySHA256');i.need(dig(binary) and complete_stdout(commands[1]).strip()=='arm64' and 'privateTempRootEmpty' not in row,'actual compiled arm64 executable')
   elif n=='run':
    i.need(dig(binary) and row.get('binarySHA256')==binary and row.get('privateTempRootEmpty') is True and complete_stdout(commands[0])==i.MARKER+'\n','actual same binary/exact marker/private temp cleanup')
   else:i.need('binarySHA256' not in row and 'privateTempRootEmpty' not in row,'unexpected binary/temp record')
  else:i.need('binarySHA256' not in row and 'privateTempRootEmpty' not in row,'unvalidated result on blocked phase')
 if complete:
  i.need(tuple(names)==i.PHASES and all(r['status']=='ok' for r in rows) and end-first<=i.TOTAL and dig(binary),'actual complete one host result')
 elif rows:i.need(all(r['status']=='ok' for r in rows[:-1]) and rows[-1]['status']=='error','blocked prefix only')
 return binary
def parse(raw,run,commit,repo,expected_status):
 i.need(re.fullmatch(r'[1-9][0-9]{0,19}',run) and re.fullmatch(r'[a-f0-9]{40}',commit) and type(raw) is bytes and 0<len(raw)<=i.STREAM_LIMIT,'exact receipt identity/bound')
 repo=Path(repo).resolve();i.need(i.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact activation checkout');tool=i.input_guard(repo)
 v=json.loads(raw,object_pairs_hook=i.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
 i.need(type(v) is dict and {'schema','run','commit','status','phaseLedger'}<=set(v) and i.canon(v)==raw and (v['schema'],v['run'],v['commit'])==(i.SCHEMA,run,commit),'exact canonical private envelope')
 i.need(expected_status in ('complete','blocked') and v['status']==expected_status,'public/private status match')
 complete=v['status']=='complete';binary=verify_ledger(v['phaseLedger'],complete,tool)
 if not complete:
  i.need(set(v)=={'schema','run','commit','status','phaseLedger','blocker'} and type(v['blocker']) is str and 0<len(v['blocker'])<=120,'blocked no result')
  if v['phaseLedger']:i.need(v['blocker']==v['phaseLedger'][-1]['error']['type'],'blocked error identity')
  else:i.need(v['blocker']=='UnexpectedInvocationExit','outer fallback only')
  return dict(classification='blocked-no-complete-D04-extracted-host-result',complete=False,actualAppleSwift=False,lastPhase=v['phaseLedger'][-1]['phase'] if v['phaseLedger'] else None,blocker=v['blocker'])
 i.need(set(v)=={'schema','run','commit','status','phaseLedger','result'} and i.canon(v['result'])==i.canon(i.result_for(binary)),'exact extracted source/binary/scope facts')
 return dict(classification='complete-apple-extracted-purge-synthetic-manifest-and-keys',complete=True,actualAppleSwift=True,binarySHA256=binary,actualExtractedPurgeLeaf=True,syntheticManifestAndKeys=True,actualProductDurability=False)
def receiver(repo):
 raw=i.exact(repo,'HEAD',OLD,SHA);m=types.ModuleType('d04_extracted_zip_cipher_receiver');m.__file__=str(repo/OLD);prior=sys.modules.get(m.__name__);sys.modules[m.__name__]=m
 try:exec(compile(raw,m.__file__,'exec'),m.__dict__)
 finally:
  if prior is None:sys.modules.pop(m.__name__,None)
  else:sys.modules[m.__name__]=prior
 return m
def verify(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age,expected_status):
 repo=Path(repo).resolve()
 i.need(i.git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual activation checkout')
 folder=repo/'ci/d04-purge-leaf-host-execution-draft'
 i.need(HERE==folder and Path(i.__file__).resolve()==folder/'invoke.py','receipt must execute tracked activation modules')
 for name in ('invoke.py','receipt.py'):
  raw=i.regular(folder/name)
  i.need(raw==i.blob(repo,commit,'ci/d04-purge-leaf-host-execution-draft/'+name),'actual activation receiver code')
 m=receiver(repo)
 with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
  m.zip_cipher(zip_path,zip_sha,cipher_sha,cipher)
  cipher.seek(0,2);i.need(0<cipher.tell()<=2*i.STREAM_LIMIT,'bounded host ciphertext');cipher.seek(0)
  p=sp.run([age,'--decrypt','-i',str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
  i.need(p.returncode==0 and 0<plain.tell()<=i.STREAM_LIMIT,'actual age authentication/bound failed')
  plain.seek(0);return parse(plain.read(i.STREAM_LIMIT+1),run,commit,repo,expected_status)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('zip',type=Path);p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--identity',type=Path,required=True);p.add_argument('--age',required=True);p.add_argument('--status',choices=('complete','blocked'),required=True);a=p.parse_args()
 try:r=verify(a.zip,a.zip_sha,a.cipher_sha,a.run,a.commit,a.repo,a.identity,a.age,a.status)
 except Exception:print('D04 PRIVATE EXTRACTED HOST RECEIPT REJECTED');raise SystemExit(1)
 print(i.canon(r).decode())
