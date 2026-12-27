"""Shared dormant association-only RC preflight; no native execution."""
import hashlib,os,sys,types
from pathlib import Path
PDF='ci/pdf-deadline-rc-metal-draft/setup.py'
SHA='ae9f907989edd960fd5f44ac6a423450f28be07eddbe9149250445a2de7ad3e9'
ALIASES=('/Applications/Xcode_27.3.app/Contents/Developer','/Applications/Xcode-27.3.app/Contents/Developer')
RC='/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer'
SDK='/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk'
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def load(repo):
 repo=Path(repo).resolve();path=repo/PDF;raw=path.read_bytes()
 need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==SHA,'exact reviewed PDF setup adapter')
 m=types.ModuleType('exact_association_rc_setup');m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def selection(selected,resolve):
 need(selected in ALIASES,'exact association developer alias')
 resolved=resolve(selected);need(resolved in ALIASES+(RC,),'exact RC developer realpath')
 return resolved
def setup(m,mode,repo,selected,resolve):
 dev=selection(selected,resolve);c,metal,runtime,b=m.inputs(repo)
 if mode=='toolchain':
  p=b.bounded_run(['xcrun','--sdk','iphonesimulator','--show-sdk-path'],timeout=30,check=False,capture_output=True,text=True)
  need(type(p.returncode) is int and p.returncode==0,'actual simulator SDK path')
  candidate=b.decode(p.stdout).removesuffix('\n')
  need(candidate in tuple(x+SDK for x in ALIASES+(RC,)) and resolve(candidate)==dev+SDK,'exact selected simulator SDK')
  m.toolchain(c,metal,b,b.bounded_run)
 elif mode=='runtime':m.runtime_gate(runtime,b,b.bounded_run)
 else:raise ValueError('invalid setup mode')
def realpath(p):
 q=Path(p).resolve(strict=True);need(q.is_dir(),'selected path is not directory');return str(q)
if __name__=='__main__':
 need(len(sys.argv)==2,'exact setup phase')
 repo=Path.cwd();setup(load(repo),sys.argv[1],repo,os.environ.get('DEVELOPER_DIR'),realpath)
