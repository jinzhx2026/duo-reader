"""Private authentic age + exact activation source replay only."""
import argparse,sys,re,subprocess as sp,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import support as s,mutation,build_exec,host,lifecycle as life,replay
DIR='ci/k2-note-source-lifecycle-draft';OLD='ci/combined39-b-early-receiver-draft/verify.py';SHA='d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b'
def parse(raw,run,commit,repo):
 repo=Path(repo).resolve();s.need(type(raw) is bytes and 0<len(raw)<=8<<20 and re.fullmatch('[1-9][0-9]{0,19}',run) and re.fullmatch('[a-f0-9]{40}',commit) and s.git(repo,'rev-parse','HEAD').decode().strip()==commit,'bounded exact activation')
 mods=s.modules(repo);b,h=mods[2:4];r=h.obj(raw);s.need(b.canon(r)==raw and (r.get('schema'),r.get('run'),r.get('commit'))==(life.SCHEMA,run,commit),'exact private canonical report')
 return replay.replay(repo,r)
def verify(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age):
 repo=Path(repo).resolve();s.need(HERE==repo/DIR,'actual activation receiver location')
 for m in (s,mutation,build_exec,host,life,replay,sys.modules[__name__]):
  p=Path(m.__file__).resolve();s.need(p.parent==HERE and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==s.git(repo,'show',commit+':'+DIR+'/'+p.name),'actual tracked receiver source')
 raw=s.exact(repo,OLD,SHA,commit);m=types.ModuleType('k2note_cipher');m.__file__=str(repo/OLD);prior=sys.modules.get(m.__name__);sys.modules[m.__name__]=m
 try:exec(compile(raw,m.__file__,'exec'),m.__dict__)
 finally:
  if prior is None:sys.modules.pop(m.__name__,None)
  else:sys.modules[m.__name__]=prior
 with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
  m.zip_cipher(zip_path,zip_sha,cipher_sha,cipher);cipher.seek(0,2);s.need(0<cipher.tell()<=9<<20,'bounded ciphertext');cipher.seek(0)
  p=sp.run([age,'--decrypt','-i',str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
  s.need(p.returncode==0 and 0<plain.tell()<=8<<20,'actual age authentication');plain.seek(0);return parse(plain.read((8<<20)+1),run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('zip',type=Path);p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',required=True,type=Path);p.add_argument('--identity',required=True,type=Path);p.add_argument('--age',required=True);a=p.parse_args()
 try:print(s.modules(a.repo)[2].canon(verify(a.zip,a.zip_sha,a.cipher_sha,a.run,a.commit,a.repo,a.identity,a.age)).decode())
 except Exception:print('K2 PRIVATE MOUNTED NOTE RECEIPT REJECTED');raise SystemExit(1)
