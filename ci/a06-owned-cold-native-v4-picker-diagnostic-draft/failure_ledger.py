"""Bounded read-only failure diagnostic on the exact owned app container.

No private source paths or raw marker contents are emitted. A valid flag
is a file observation, not a timestamp, UI pixel, callback count or proof
that an event did not happen when its best-effort writer is absent.
"""
import argparse,contextlib,errno,json,os,plistlib,re,stat,subprocess as sp,uuid
from pathlib import Path
VERSION='A06-V4-PICKER-FAILURE-1'
PREFIX='A06 PICKER FAILURE DIAGNOSTICS '
BUNDLE='com.jin.duoreader';LOG_LIMIT=8<<20
OLD=('handoff','created','cancelled','dismissed','selected')
NEW=('request-entered','request-accepted','shelf-onDismiss','picker-representable-onAppear','picker-representable-onDisappear','delegate-cancel','delegate-pick')
DURABLE='files-observed'
NAMES=OLD+NEW+(DURABLE,)
STATUS={'present','single-match','other','duplicate','absent','malformed','unavailable'}
class Malformed(Exception):pass
class Unavailable(Exception):pass
def need(x,msg):
 if not x:raise Malformed(msg)
def canonical(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False)
def uid(x):
 need(type(x) is str and re.fullmatch(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}',x) is not None and str(uuid.UUID(x)).upper()==x.upper(),'exact UUID');return x
def classify_os(exc,missing='unavailable'):
 if exc.errno==errno.ENOENT:return missing
 if exc.errno in (errno.ELOOP,errno.ENOTDIR,errno.EISDIR):return 'malformed'
 return 'unavailable'
def stable(s):
 return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
@contextlib.contextmanager
def directory(name,parent=None):
 try:fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
 except OSError as e:
  if classify_os(e)=='malformed':raise Malformed('unsafe directory') from None
  raise Unavailable('directory unavailable') from None
 try:yield fd
 finally:os.close(fd)
def bounded(fd,name,limit,missing='absent'):
 # No path traversal: caller supplies fixed single-component names.
 need(type(name) is str and name not in ('','.','..') and '/' not in name,'unsafe component')
 try:before=os.stat(name,dir_fd=fd,follow_symlinks=False)
 except OSError as e:return classify_os(e,missing),None
 if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or not 0<before.st_size<=limit:return 'malformed',None
 try:
  f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
  try:
   start=os.fstat(f)
   if stable(before)!=stable(start):return 'malformed',None
   data=b''
   while len(data)<=limit:
    p=os.read(f,limit+1-len(data))
    if not p:break
    data+=p
   end=os.fstat(f);again=os.stat(name,dir_fd=fd,follow_symlinks=False)
   if len(data)!=before.st_size or len(data)>limit or stable(before)!=stable(end) or stable(before)!=stable(again):return 'malformed',None
   return 'present',data
  finally:os.close(f)
 except OSError as e:return classify_os(e,'unavailable'),None
def marker(fd,n,allowed):
 status,b=bounded(fd,n,64)
 if status!='present':return status
 return allowed.get(b,'malformed')
def tmp_markers(root):
 try:
  with directory('tmp',root) as fd:
   values={n:marker(fd,'d09-'+n,{b'\x01':'present'}) for n in OLD if n!='selected'}
   values['selected']=marker(fd,'d09-selected',{b'single-match':'single-match',b'other':'other'})
   values.update({n:marker(fd,'d09-a06-'+n,{b'\x01':'present'}) for n in NEW})
   return values
 except Malformed:return {n:'malformed' for n in OLD+NEW}
 except Unavailable:return {n:'unavailable' for n in OLD+NEW}
def durable(root):
 try:
  with directory('Library',root) as lib, directory('Application Support',lib) as support:
   return marker(support,'a06-files-observed',{b'single-match':'single-match',b'other':'other',b'duplicate':'duplicate'})
 except Malformed:return 'malformed'
 except Unavailable:return 'unavailable'
class UniqueDict(dict):
 def __setitem__(self,k,v):
  need(k not in self,'duplicate metadata');super().__setitem__(k,v)
def verify_container_fd(root):
 state,data=bounded(root,'.com.apple.mobile_container_manager.metadata.plist',1<<20,'unavailable')
 if state=='unavailable':raise Unavailable('app metadata unavailable')
 need(state=='present','unsafe app metadata')
 try:meta=plistlib.loads(data,dict_type=UniqueDict)
 except Exception:raise Malformed('invalid app metadata') from None
 need(isinstance(meta,dict) and meta.get('MCMMetadataIdentifier')==BUNDLE,'wrong app data container identity')
def empty(record_failed,collect_failed,identity):
 need(type(record_failed) is bool and type(collect_failed) is bool and (record_failed or collect_failed),'failure-only collector')
 return dict(version=VERSION,recordFailed=record_failed,collectFailed=collect_failed,container=identity,markers={n:'unavailable' for n in NAMES})
def owned_container(udid,home,run=sp.check_output):
 # Exact same dedicated UUID and bundle. No broad simctl inventory, no
 # installation/launch/cleanup, no retries, timeout limited to eight seconds.
 uid(udid)
 try:raw=run(['xcrun','simctl','get_app_container',udid,BUNDLE,'data'],stderr=sp.DEVNULL,text=True,timeout=8)
 except (OSError,sp.SubprocessError):raise Unavailable('simulator container unavailable') from None
 need(type(raw) is str and len(raw)<=4096,'bounded exact app path')
 path=Path(raw.strip());need(path.is_absolute() and path.name!='','absolute data container')
 try:
  expected=(home.resolve(strict=True)/'Library/Developer/CoreSimulator/Devices'/udid/'data/Containers/Data/Application')
  need(expected.resolve(strict=True)==expected,'linked device/application ancestor')
  resolved=path.resolve(strict=True)
  need('..' not in path.parts and stat.S_ISDIR(path.lstat().st_mode) and not path.is_symlink() and resolved.parent==expected and path.name==resolved.name,'wrong exact app root')
  uid(resolved.name)
 except OSError:raise Unavailable('actual container path unavailable') from None
 return resolved
def creation(log,udid):
 # Read only existing private native log. Its own writer is alive, but
 # this snapshot is taken after record/collect returned, before cleanup.
 # A stable bounded read is required; no log body is ever emitted here.
 uid(udid);path=Path(log).resolve();need(path==Path(log).absolute(),'unsafe log path')
 with directory(str(path.parent)) as fd:
  state,raw=bounded(fd,path.name,LOG_LIMIT,'unavailable')
 if state=='unavailable':raise Unavailable('owned creation log unavailable')
 need(state=='present','invalid owned creation log')
 try:rows=[line for line in raw.decode('utf8','strict').splitlines() if line.startswith('A06_CREATED_UUID ')]
 except UnicodeError:raise Malformed('invalid owned log encoding') from None
 need(rows==['A06_CREATED_UUID '+udid],'exact single owned creation')
 need(not any(l.startswith('A06_CLEANUP ') or l.startswith(PREFIX) for l in raw.decode('utf8','strict').splitlines()),'collector pre-cleanup only')
def collect(record_failed,collect_failed,udid,log,home,query=sp.check_output):
 report=empty(record_failed,collect_failed,'unavailable')
 try:
  creation(log,udid);path=owned_container(udid,home,query)
  with directory(str(path)) as fd:
   verify_container_fd(fd)
   report['container']='verified'
   report['markers']={**tmp_markers(fd),DURABLE:durable(fd)}
 except Malformed:report=empty(record_failed,collect_failed,'malformed')
 except (Unavailable,OSError,ValueError,RuntimeError,TypeError):report=empty(record_failed,collect_failed,'unavailable')
 return report
def shape(report):
 need(set(report)=={'version','recordFailed','collectFailed','container','markers'} and report['version']==VERSION and type(report['recordFailed']) is bool and type(report['collectFailed']) is bool and (report['recordFailed'] or report['collectFailed']),'exact failure-only schema')
 need(report['container'] in ('verified','unavailable','malformed') and set(report['markers'])==set(NAMES),'exact fixed marker inventory')
 for n,s in report['markers'].items():
  allowed={'absent','malformed','unavailable'}|({'single-match','other'} if n=='selected' else {'single-match','other','duplicate'} if n==DURABLE else {'present'})
  need(s in allowed,'exact marker status')
 if report['container']!='verified':need(set(report['markers'].values())=={'unavailable'},'unverified container cannot make observations')
 return report
def main():
 p=argparse.ArgumentParser();p.add_argument('--record-failed',required=True,choices=('0','1'));p.add_argument('--collect-failed',required=True,choices=('0','1'));a=p.parse_args()
 record_failed=a.record_failed=='1';collect_failed=a.collect_failed=='1'
 if not (record_failed or collect_failed):return 2
 # Fixed path and current exact native-owned environment only.
 try:r=shape(collect(record_failed,collect_failed,os.environ.get('PHONE_UDID'),Path.cwd()/'citation-proof/run.log',Path.home()))
 except Exception:r=shape(empty(record_failed,collect_failed,'unavailable'))
 print(PREFIX+canonical(r),flush=True)
 return 0
if __name__=='__main__':raise SystemExit(main())
