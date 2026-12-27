"""Private state-only migration receipt authentication; no full native acceptance."""
import argparse,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import build as b,bridge as h,lifecycle as life,replay as r
DIR='ci/f02-f03-files-migration-native-draft'
OLD='ci/combined39-b-early-receiver-draft/verify.py';SHA='d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b'
def parse(raw,run,commit,repo):
 b.need(type(raw) is bytes and 0<len(raw)<=8<<20 and re.fullmatch(r'[1-9][0-9]{0,19}',run) and re.fullmatch(r'[a-f0-9]{40}',commit),'bounded exact receipt identity')
 repo=Path(repo).resolve();b.need(b.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact activation checkout')
 v=h.obj(raw);b.need(b.canon(v)==raw and v.get('schema')==life.SCHEMA and v.get('run')==run and v.get('commit')==commit,'canonical exact migration diagnostic')
 return r.replay(repo,v)
def verify(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age):
 repo=Path(repo).resolve();b.need(b.git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual activation checkout')
 b.need(HERE==repo/DIR and all(Path(m.__file__).resolve()==repo/DIR/n for m,n in ((b,'build.py'),(h,'bridge.py'),(life,'lifecycle.py'),(r,'replay.py'))),'actual tracked receiver modules')
 for n in ('build.py','bridge.py','lifecycle.py','replay.py','receipt.py'):
  path=repo/DIR/n;data=path.read_bytes();b.need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and data==b.git(repo,'show',commit+':'+DIR+'/'+n),'exact activation module bytes')
 raw=b.exact(repo,OLD,SHA);m=types.ModuleType('f23m_zip_cipher');m.__file__=str(repo/OLD);prior=sys.modules.get(m.__name__);sys.modules[m.__name__]=m
 try:exec(compile(raw,m.__file__,'exec'),m.__dict__)
 finally:
  if prior is None:sys.modules.pop(m.__name__,None)
  else:sys.modules[m.__name__]=prior
 with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
  m.zip_cipher(zip_path,zip_sha,cipher_sha,cipher);cipher.seek(0,2);b.need(0<cipher.tell()<=9<<20,'bounded migration ciphertext');cipher.seek(0)
  p=sp.run([age,'--decrypt','-i',str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
  b.need(p.returncode==0 and 0<plain.tell()<=8<<20,'actual age authentication/bound')
  plain.seek(0);return parse(plain.read((8<<20)+1),run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('zip',type=Path);p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',required=True,type=Path);p.add_argument('--identity',required=True,type=Path);p.add_argument('--age',required=True);a=p.parse_args()
 try:result=verify(a.zip,a.zip_sha,a.cipher_sha,a.run,a.commit,a.repo,a.identity,a.age)
 except Exception:print('F02 F03 PRIVATE MIGRATION RECEIPT REJECTED');raise SystemExit(1)
 print(b.canon(result).decode())
