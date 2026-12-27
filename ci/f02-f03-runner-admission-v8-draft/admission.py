"""Only exact typed ENOENT before first owned runner app admission."""
import hashlib,re,subprocess as sp,uuid
from pathlib import Path
ACTUAL='dc449ad4caf0d7e292d4a15892ca7573e3f9f92d'
BRIDGE='ci/f02-f03-files-migration-native-draft/bridge.py'
BRIDGE_SHA='1a38764de67c8ad70b96013f34e9c8f881bfd9863a3cc7c451a5f1f613bf494d'
RUNNER='com.jin.duoreader.uitests.xctrunner'
VERSION='F02-F03-RUNNER-APP-ADMISSION-ENOENT-V8'
HEADER=rb'An error was encountered processing the command \(domain=NSPOSIXErrorDomain, code=2\):(?:\r?\n|$)'
class RunnerContainerPending(FileNotFoundError):pass
def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact_pending(result,args):
 # Structured rc/domain/code and empty stdout only. Never match text
 # mentioning ENOENT in another domain, success, timeout or stale path.
 if not (type(result.returncode) is int and result.returncode==2 and result.args==args and result.stdout==b'' and type(result.stderr) is bytes and 0<len(result.stderr)<=4096):return False
 raw=result.stderr
 return re.match(b'^'+HEADER,raw) is not None and raw.count(b'An error was encountered processing the command (domain=')==1
def scope(host):
 native=host.native;lease=native.lease;uid=lease.udid;root=native.root
 need(type(uid) is str and str(uuid.UUID(uid)).upper()==uid and lease.issued is True and isinstance(root,Path) and root.is_absolute() and root.resolve()==root and root.is_dir() and root.parts[-2:]==(uid,'data'),'exact owned runner root')
 return ['xcrun','simctl','get_app_container',uid,RUNNER,'app']
def wrapper(original):
 def inspect(host,stage):
  host.guard()
  # Existing Host.run owns its original 300s first-stage polling window;
  # no additional wait, command, timeout, or retry loop is introduced.
  if host.folder is not None or host.prior or host.rows or getattr(host,'_v8_runner_app_admitted',False):
   return original(host,stage)
  wanted=scope(host);collector=host.native.lease.v;previous=collector.bounded_run
  def observed(args,*a,**kw):
   p=previous(args,*a,**kw)
   if args!=wanted:return p
   need(not a and kw==dict(timeout=45,check=False,capture_output=True,text=True),'exact original runner app query command')
   if p.returncode==0:
    host._v8_runner_app_admitted=True
    return p
   if exact_pending(p,wanted):
    host.guard()
    # Only before first app success, folder/ACK/checkpoint; the original
    # FileNotFoundError catch handles this typed pending result. Any other
    # actual failure is passed unchanged into original strict Lease.cmd.
    need(host.folder is None and not host.prior and not host.rows and not getattr(host,'_v8_runner_app_admitted',False),'no retry after admission')
    raise RunnerContainerPending('exact owned runner app not yet present')
   return p
  collector.bounded_run=observed
  try:return original(host,stage)
  finally:collector.bounded_run=previous
 return inspect
def install(repo,h):
 repo=Path(repo).resolve();p=repo/BRIDGE
 def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
 git('merge-base','--is-ancestor',ACTUAL,'HEAD')
 need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and hashlib.sha256(p.read_bytes()).hexdigest()==BRIDGE_SHA and p.read_bytes()==git('show',ACTUAL+':'+BRIDGE)==git('show','HEAD:'+BRIDGE),'exact actual bridge bytes')
 need(Path(h.__file__).resolve()==p and h.Host.inspect.__code__.co_filename==str(p) and h.Host.inspect.__name__=='inspect' and h.b.RUNNER==RUNNER,'exact actual bridge method')
 h.Host.inspect=wrapper(h.Host.inspect)
