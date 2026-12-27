"""Exact private current OS state receipt, true age authentication in future."""
import argparse,hashlib,json,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import support as s,invoke as i,transaction as t,replay
OLD='ci/combined39-b-early-receiver-draft/verify.py';SHA='d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b'
def unique(rows):
 d={}
 for k,v in rows:s.need(k not in d,'duplicate JSON');d[k]=v
 return d
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def parse(raw,run,commit,repo):
 s.need(type(raw) is bytes and 0<len(raw)<=8<<20 and re.fullmatch(r'[1-9][0-9]{0,19}',run) and re.fullmatch(r'[a-f0-9]{40}',commit),'bounded exact receipt identity')
 repo=Path(repo).resolve();s.need(s.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact activation checkout')
 v=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite')))
 s.need(canon(v)==raw and v.get('schema')==i.SCHEMA and v.get('scope')==i.SCOPE and v.get('run')==run and v.get('commit')==commit and type(v.get('diagnosticCompleted')) is bool,'exact private current OS report')
 return replay.validate(repo,v)
def verify(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age):
 repo=Path(repo).resolve();s.need(s.git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual activation checkout')
 here=repo/s.DIR
 for n,m in [('support.py',s),('invoke.py',i),('transaction.py',t),('replay.py',replay),('receipt.py',sys.modules[__name__])]:
  p=here/n;s.need(Path(m.__file__).resolve()==p and p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==s.git(repo,'show',commit+':'+s.DIR+'/'+n),'actual exact activation receiver modules')
 data=s.exact(repo,OLD,SHA,commit);m=types.ModuleType('d06_current_os_zip');m.__file__=str(repo/OLD);sys.modules[m.__name__]=m
 try:exec(compile(data,m.__file__,'exec'),m.__dict__)
 finally:sys.modules.pop(m.__name__,None)
 with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
  m.zip_cipher(zip_path,zip_sha,cipher_sha,cipher);cipher.seek(0,2);s.need(0<cipher.tell()<=9<<20,'bounded ciphertext');cipher.seek(0)
  p=sp.run([age,'--decrypt','-i',str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
  s.need(p.returncode==0 and 0<plain.tell()<=8<<20,'actual age authentication and bound')
  plain.seek(0);return parse(plain.read((8<<20)+1),run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('zip',type=Path);p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--identity',type=Path,required=True);p.add_argument('--age',required=True);a=p.parse_args()
 try:r=verify(a.zip,a.zip_sha,a.cipher_sha,a.run,a.commit,a.repo,a.identity,a.age)
 except Exception:print('D06 CURRENT OS PRIVATE STATE RECEIPT REJECTED');raise SystemExit(1)
 print(canon(r).decode())
