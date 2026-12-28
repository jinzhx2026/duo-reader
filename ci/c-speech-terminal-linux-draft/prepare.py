"""Dormant C exact source-only extraction; never compiles or invokes Apple."""
import argparse,hashlib,importlib.util,json,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
SOURCE='ci/c-speech-cancel-terminal-draft';FREEZE='ce0d36ac7a5403e665611863639d7caf92d18bfb';TREE='985f00b0fd6312e9878355fc613ecc0fa42134bd'
ACT='78e94919ff2500b96f36e271248faf99b0763621';ACT_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEWMAP='2b353c6c3e12e081542547cfd86d1e592c95d18d98d12f4b3de0dd913d6edafc'
RUN='ci/combined36-purge-filelist-draft/run.py'
RUNSHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75'
LAMP='DuoReader/ReadingLamp.swift';PRE='a3ce55fb5a9d114f7dadff285f9264b157e3749366995b0c81ec3c3bd93f9e34';POST='d23ee8a9a0c5a6ae8581b80b2952432dcd0cd0d2b04e474c3798e0daf4bcf6e6'
PATCH='3de539c2e4cae9b63774134f28c29bc5c2b6f88e15ee5251147335d6911f7c8e';HELPER='57bf0b2805cd2214d98102a71d4b8a02c8122b6cda79ecde38c502de4f848e92';FIXTURE='ab5cb9b101fc903163946dbd1bac4ff0f327cb487d7aac1dc969519db5e4ee4a'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,umask=0o022)
def exact(root,ref,n,digest):
 p=root/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==digest and raw==git(root,'show',ref+':'+n),'exact tracked source '+n);return raw
def derive(root,ref):
 root=Path(root).resolve();need(Path.cwd().resolve()==root and git(root,'rev-parse','HEAD').decode().strip()==ref,'exact checkout')
 for r,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(root,'rev-parse',r+'^{tree}').decode().strip()==t,'exact source tree');git(root,'merge-base','--is-ancestor',r,ref)
 need(git(root,'ls-tree','-r',FREEZE,'--',SOURCE)==git(root,'ls-tree','-r',ref,'--',SOURCE),'exact frozen source inventory')
 raw=exact(root,ref,RUN,RUNSHA);need(raw==git(root,'show',ACT+':'+RUN),'exact prior36 runner')
 spec=importlib.util.spec_from_file_location('c_terminal_prior36',root/RUN);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 ctx=m.load(root,ref);_,before=ctx[5].reconstruct(root,ref,fixture_bytes=False)
 rows={n:sha(b) for n,b in before.items()};need(len(rows)==36 and mapsha(rows)==MAP and rows[LAMP]==PRE,'exact actual36 source')
 patch=exact(root,ref,SOURCE+'/speech-cancel-terminal.patch',PATCH);fixture=exact(root,ref,SOURCE+'/SpeechTerminalChecks.swift',FIXTURE)
 with tempfile.TemporaryDirectory(prefix='c-terminal-extract-') as td:
  top=Path(td);tree=top/'tree';p=tree/LAMP;p.parent.mkdir(parents=True);p.write_bytes(before[LAMP]);p.chmod(0o644);pf=top/'patch';pf.write_bytes(patch)
  need(git(tree,'apply','--numstat','-z',str(pf)).split(b'\t',2)[2].rstrip(b'\0').decode()==LAMP,'exact one path')
  git(tree,'apply','--check','--whitespace=error',str(pf));git(tree,'apply','--whitespace=error',str(pf));after=p.read_bytes();need(sha(after)==POST and p.stat().st_mode&0o777==0o644 and mapsha({**rows,LAMP:POST})==NEWMAP,'exact postimage')
  git(tree,'apply','--reverse','--check',str(pf));git(tree,'apply','--reverse',str(pf));need(p.read_bytes()==before[LAMP],'exact reversal')
 start=after.index(b'// Terminal callbacks can arrive out of order');end=after.index(b'private final class LampSpeaker:',start)
 helper=b'import Foundation\n\n'+after[start:end];need(sha(helper)==HELPER,'exact extracted Foundation helper')
 need(b'AVSpeechSynthesizer' not in helper and b'import Foundation' in helper,'only Foundation identity helper')
 return helper,fixture
def prepare(root,ref,out):
 h,f=derive(root,ref);out=Path(out).resolve();root=Path(root).resolve();need(out.is_dir() and not out.is_relative_to(root) and not list(out.iterdir()),'fresh isolated output')
 for n,b in (('LampSpeechTerminal.swift',h),('SpeechTerminalChecks.swift',f)):
  with (out/n).open('xb') as w:w.write(b)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);p.add_argument('--out',required=True,type=Path);a=p.parse_args();prepare(a.repo,a.ref,a.out)
