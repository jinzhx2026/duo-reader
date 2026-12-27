"""Authenticate exact compile-style ciphertext ZIP before F03 report replay."""
import argparse,base64,json,math,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import invoke as i
OLD='ci/combined39-b-early-receiver-draft/verify.py';SHA='d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b'
def realnum(x):i.need(type(x) in (int,float) and math.isfinite(x),'invalid phase clock');return x
def verify_ledger(rows,complete):
 i.need(type(rows) is list and len(rows)<=len(i.phases()),'phase ledger bound')
 names=[];end=None
 for row in rows:
  i.need(type(row) is dict and {'phase','start','end','status'}<=set(row)<={'phase','start','end','status','error','commandFailure'} and row['status'] in ('ok','error'),'phase record shape')
  names.append(row['phase']);a,z=realnum(row['start']),realnum(row['end']);i.need(a<=z and (end is None or end<=a),'phase clock order');end=z
  if 'error' in row:
   e=row['error'];i.need(row['status']=='error' and type(e) is dict and set(e)=={'type','detail'} and type(e['type']) is str and 0<len(e['type'])<=120 and type(e['detail']) is str and len(e['detail'])<=1000,'phase error shape')
  if 'commandFailure' in row:
   c=row['commandFailure'];keys={'returnCode','stderrBytes','stderrSHA256'}
   rich=row['phase'] in ('toolchain','source','compile-baseline','compile-candidate')
   if rich:keys|={'stderrTail','tailSHA256','tailBytes'}
   i.need(row['status']=='error' and set(c)==keys and type(c['returnCode']) is int and c['returnCode']!=0 and type(c['stderrBytes']) is int and 0<=c['stderrBytes']<=1<<20 and re.fullmatch(r'[a-f0-9]{64}',c['stderrSHA256']),'actual failed command status')
   if rich:
    i.need(type(c['tailBytes']) is int and c['tailBytes']==min(c['stderrBytes'],128<<10) and type(c['stderrTail']) is str and len(c['stderrTail'])==4*((c['tailBytes']+2)//3),'private stderr tail bounds')
    raw=base64.b64decode(c['stderrTail'],validate=True);i.need(len(raw)==c['tailBytes'] and i.sha(raw)==c['tailSHA256'],'private stderr tail digest')
    if c['stderrBytes']==c['tailBytes']:i.need(c['stderrSHA256']==c['tailSHA256'],'actual whole stderr digest')
 i.need(tuple(names)==i.phases()[:len(names)],'exact ordered benchmark phases')
 if complete:i.need(tuple(names)==i.phases() and all(r['status']=='ok' and 'commandFailure' not in r for r in rows),'all five actual phases complete')
 elif rows:i.need(all(r['status']=='ok' for r in rows[:-1]) and rows[-1]['status']=='error','failure-only prefix')
def parse(raw,run,commit,repo,expected_status):
 i.need(re.fullmatch(r'[1-9][0-9]{0,19}',run) and re.fullmatch(r'[a-f0-9]{40}',commit) and 0<len(raw)<=1<<20,'exact receipt identity and size')
 repo=Path(repo).resolve();i.need(i.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact activation source checkout')
 m=i.load(repo);v=json.loads(raw,object_pairs_hook=m.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
 i.need(i.canon(v)==raw and type(v) is dict and {'schema','run','commit','status','phaseLedger'}<=set(v) and (v['schema'],v['run'],v['commit'])==(i.SCHEMA,run,commit) and v['status'] in ('blocked','complete'),'exact canonical receipt envelope')
 i.need(expected_status in ('complete','blocked') and v['status']==expected_status,'public status/receipt mismatch');complete=v['status']=='complete';verify_ledger(v['phaseLedger'],complete)
 if not complete:
  i.need(set(v)=={'schema','run','commit','status','phaseLedger','blocker'} and type(v['blocker']) is str and 0<len(v['blocker'])<=120,'blocked no raw timings/result')
  return dict(classification='blocked-no-benchmark-result',complete=False,actualAppleSwift=False)
 i.need(set(v)=={'schema','run','commit','status','phaseLedger','result'},'exact complete benchmark envelope')
 r=v['result'];i.need(set(r)=={'version','scope','source','binarySHA256','pairs','medians','elapsedSeconds','actualAppleSwift'} and r['version']=='F03-COLD-COUNT-BENCHMARK-1' and r['scope']=='Apple-host-synthetic-process-cold-not-OS-cache-or-device' and r['actualAppleSwift'] is True and 0<realnum(r['elapsedSeconds'])<=1800,'actual host benchmark shape')
 expected=dict(baseline=m.PRE,candidate=m.POST,parserSHA256=m.PARSER_SHA,benchmarkSHA256=m.BENCH_SHA,actualMap=m.MAP)
 i.need(i.canon(r['source'])==i.canon(expected),'actual two-source provenance')
 hashes=r['binarySHA256'];i.need(type(hashes) is dict and set(hashes)==set(m.VARIANTS) and all(re.fullmatch(r'[a-f0-9]{64}',x) for x in hashes.values()) and len(set(hashes.values()))==2,'actual binary hashes')
 i.need(i.canon(m.medians(r['pairs']))==i.canon(r['medians']),'all five exact paired reports/medians')
 return dict(classification='complete-apple-host-synthetic-benchmark',complete=True,actualAppleSwift=True,binarySHA256=hashes,medians=r['medians'],pairs=r['pairs'])
def receiver(repo):
 raw=i.exact(repo,OLD,SHA);m=types.ModuleType('f03_zip_cipher_receiver');m.__file__=str(repo/OLD);prior=sys.modules.get(m.__name__);sys.modules[m.__name__]=m
 try:exec(compile(raw,m.__file__,'exec'),m.__dict__)
 finally:
  if prior is None:sys.modules.pop(m.__name__,None)
  else:sys.modules[m.__name__]=prior
 return m
def verify(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age,expected_status):
 repo=Path(repo).resolve();m=receiver(repo)
 with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
  m.zip_cipher(zip_path,zip_sha,cipher_sha,cipher)
  p=sp.run([age,'--decrypt','-i',str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
  i.need(p.returncode==0 and 0<plain.tell()<=1<<20,'actual age authentication/bound failed')
  plain.seek(0);return parse(plain.read((1<<20)+1),run,commit,repo,expected_status)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('zip',type=Path);p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--identity',type=Path,required=True);p.add_argument('--age',required=True);p.add_argument('--status',choices=('complete','blocked'),required=True);a=p.parse_args()
 try:r=verify(a.zip,a.zip_sha,a.cipher_sha,a.run,a.commit,a.repo,a.identity,a.age,a.status)
 except Exception:print('F03 PRIVATE BENCHMARK RECEIPT REJECTED');raise SystemExit(1)
 # Explicit private caller receives only complete metrics, never raw blocked logs.
 print(i.canon(r).decode())
