"""Actual owned synthetic app observations, separate from product/UI readiness."""
import hashlib,json,os,plistlib,re,shutil,stat,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
NAME='DuoBootCapabilityProbe';BUNDLE='com.jin.duobootcapabilityprobe';APP=NAME+'.app'
MARKER='duo-boot-probe-foreground.json';WORK='post-timeout-app-work'
SIM=['xcrun','simctl'];CAP=32<<20
UUID=r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pairs(items):
 d={}
 for k,v in items:need(k not in d,'duplicate marker key');d[k]=v
 return d
def obj(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite')))
def path(value):
 need(type(value) is str and '\n' not in value and '\r' not in value,'bounded exact pathname')
 p=Path(value);need(p.is_absolute() and str(p)==value and '..' not in p.parts,'exact absolute path');return p
def owned_container(value,uid,kind):
 p=path(value);parts=p.parts;prefix=('Library','Developer','CoreSimulator','Devices',uid,'data','Containers')
 tail=parts[-(len(prefix)+3+(kind=='app')):]
 need(tail[:len(prefix)]==prefix,'exact owned simulator container route')
 expect=('Bundle','Application') if kind=='app' else ('Data','Application')
 need(tail[len(prefix):len(prefix)+2]==expect and re.fullmatch(UUID,tail[len(prefix)+2]) and (kind!='app' or tail[-1]==APP),'exact installed/data app container')
 return p
def safe_read(p,limit):
 need(p.resolve()==p,'no symlink in owned path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'bounded regular app evidence')
  raw=f.read(limit+1);b=os.fstat(f.fileno())
 c=p.lstat();stamp=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink)
 need(len(raw)==a.st_size and stamp(a)==stamp(b)==stamp(c),'app evidence changed while reading');return raw
def blob(raw):return dict(raw=raw.decode('utf8','strict'),bytes=len(raw),sha256=sha(raw))
def unblob(o,limit):
 need(type(o) is dict and set(o)=={'raw','bytes','sha256'} and type(o['raw']) is str and type(o['bytes']) is int,'exact actual raw app evidence')
 b=o['raw'].encode();need(0<len(b)<=limit and len(b)==o['bytes'] and sha(b)==o['sha256'],'exact app evidence hash');return b
def nonce(uid):need(re.fullmatch(UUID,uid),'owned UID');return uid.replace('-','').lower()
def vpath(work):p=path(work);need(p.name==WORK,'exact private build workspace');return p
def build_args(work):
 p=vpath(work)
 return ['xcodebuild','build','-quiet','-scheme',NAME,'-project',str(p/(NAME+'.xcodeproj')),'-derivedDataPath',str(p/'build'),'-sdk','iphonesimulator','-destination','generic/platform=iOS Simulator','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES','CODE_SIGNING_ALLOWED=NO']
def built_app(work):return vpath(work)/'build/Build/Products/Debug-iphonesimulator'/APP
def bundle_info(p):
 need(p.resolve()==p and p.is_dir(),'exact app directory')
 raw=safe_read(p/'Info.plist',1<<20);info=plistlib.loads(raw)
 need(type(info) is dict and info.get('CFBundleIdentifier')==BUNDLE and info.get('CFBundleExecutable')==NAME,'exact built app identity')
 raw_bin=safe_read(p/NAME,CAP)
 need(raw_bin[:4]==b'\xcf\xfa\xed\xfe','actual 64-bit Mach-O executable')
 return dict(path=str(p),infoSHA256=sha(raw),binarySHA256=sha(raw_bin),binaryBytes=len(raw_bin),bundle=info['CFBundleIdentifier'],executable=info['CFBundleExecutable'])
def check_info(row,p):
 need(type(row) is dict and set(row)=={'path','infoSHA256','binarySHA256','binaryBytes','bundle','executable'} and row['path']==str(p) and row['bundle']==BUNDLE and row['executable']==NAME and all(type(row[k]) is str and re.fullmatch('[a-f0-9]{64}',row[k]) for k in ('infoSHA256','binarySHA256')) and type(row['binaryBytes']) is int and 0<row['binaryBytes']<=CAP,'exact actual app artifact metadata')
 return row
def marker_value(row,container,uid,pid):
 need(type(row) is dict and set(row)=={'markerPath','status','marker'} and row['markerPath']==str(container/'Library/Caches'/MARKER),'exact actual marker path')
 need(row['status'] in ('absent','invalid','observed'),'exact actual marker outcome')
 if row['status']!='observed':need(row['marker'] is None,'no raw unavailable marker');raise ValueError('no genuine foreground marker')
 d=obj(unblob(row['marker'],4096));need(type(d) is dict and set(d)=={'version','bundle','nonce','pid','state'} and type(d['pid']) is int and d==dict(version='DUO-BOOT-PROBE-1',bundle=BUNDLE,nonce=nonce(uid),pid=pid,state='active'),'actual app foreground marker/PID/nonce')
 return d
def lifecycle(driver,cmd,report,uid):
 report['stage']='fresh-apps';need(BUNDLE not in cmd('fresh-apps',SIM+['listapps',uid],45),'probe app already installed')
 report['stage']='probe-work';work=driver.prepare();vpath(work);report['workDir']=work
 report['stage']='probe-generate';driver.generate(work)
 cmd('probe-build',build_args(work),180);p=built_app(work)
 report['stage']='probe-built-artifact';built=check_info(driver.artifact('built',p),p)
 report['stage']='probe-install';cmd('probe-install',SIM+['install',uid,str(p)],60);report['appInstallReturnedZero']=True
 app=owned_container(cmd('probe-installed-container',SIM+['get_app_container',uid,BUNDLE,'app'],30).strip(),uid,'app')
 report['stage']='probe-installed-artifact';installed=check_info(driver.artifact('installed',app),app)
 need(all(built[k]==installed[k] for k in ('binarySHA256','binaryBytes','infoSHA256','bundle','executable')),'installed app bytes differ')
 report['installedExactAppObserved']=True
 data=owned_container(cmd('probe-data-container',SIM+['get_app_container',uid,BUNDLE,'data'],30).strip(),uid,'data')
 report['stage']='probe-before-marker';need(driver.marker(data,False)==dict(markerPath=str(data/'Library/Caches'/MARKER),status='absent',marker=None),'stale probe marker')
 args=SIM+['launch',uid,BUNDLE,'--duo-boot-probe-nonce',nonce(uid)]
 raw=cmd('probe-launch',args,45)
 match=re.fullmatch(re.escape(BUNDLE)+r': ([1-9][0-9]{0,9})\n?',raw);need(match and int(match[1])<=2147483647,'exact actual launch returned bundle PID')
 pid=int(match[1]);report['launchPID']=pid;report['appLaunchReturnedPID']=True
 report['stage']='probe-foreground-marker';value=marker_value(driver.marker(data,True),data,uid,pid)
 report['appForegroundMarkerObserved']=True;report['foregroundMarker']=value
 report['stage']='post-timeout-owned-probe-app-foreground-observed'
def driver_types(core):
 class Actual(core.Actual):
  def prepare(self):
   p=(self.out.parent/WORK);need(p.resolve()==p and not os.path.lexists(p),'fresh private build directory')
   p.mkdir(mode=0o700)
   rows={}
   for name in ('AppDelegate.swift','project.yml'):
    src=HERE/name;raw=safe_read(src,1<<20);dest=p/name
    with dest.open('xb') as f:f.write(raw)
    rows[name]=sha(raw)
   self.emit({'appWork':dict(path=str(p),sourceSHA=rows)});return str(p)
  def generate(self,work):
   p=vpath(work);old=Path.cwd();os.chdir(p)
   try:r=self.command('probe-generate',['xcodegen','generate','--spec',str(p/'project.yml')],30)
   finally:os.chdir(old)
   q=core.outcome(r);need(q.returncode==0,'actual diagnostic XcodeGen')
  def artifact(self,label,p):
   try:row=bundle_info(p)
   except Exception:row=None
   self.emit({'appArtifact':dict(label=label,metadata=row)});return row
  def marker(self,data,wait):
   p=data/'Library/Caches'/MARKER;end=time.monotonic()+10
   if data.resolve()!=data or not data.is_dir():
    row=dict(markerPath=str(p),status='invalid',marker=None);self.emit({'appMarker':dict(wait=wait,evidence=row)});return row
   while wait and not os.path.lexists(p) and time.monotonic()<end:time.sleep(.10)
   if not os.path.lexists(p):row=dict(markerPath=str(p),status='absent',marker=None)
   else:
    try:row=dict(markerPath=str(p),status='observed',marker=blob(safe_read(p,4096)))
    except Exception:row=dict(markerPath=str(p),status='invalid',marker=None)
   self.emit({'appMarker':dict(wait=wait,evidence=row)});return row
 class Replay(core.Replay):
  def special(self,key):
   need(self.i<len(self.rows) and type(self.rows[self.i]) is dict and set(self.rows[self.i])=={key},'exact actual app event');row=self.rows[self.i][key];self.i+=1;return row
  def prepare(self):
   x=self.special('appWork');need(type(x) is dict and set(x)=={'path','sourceSHA'} and x['sourceSHA']=={n:sha((HERE/n).read_bytes()) for n in ('AppDelegate.swift','project.yml')},'exact copied diagnostic source');return str(vpath(x['path']))
  def generate(self,work):
   p=vpath(work);q=core.outcome(self.command('probe-generate',['xcodegen','generate','--spec',str(p/'project.yml')],30));need(q.returncode==0,'actual diagnostic XcodeGen')
  def artifact(self,label,p):
   x=self.special('appArtifact');need(type(x) is dict and set(x)=={'label','metadata'} and x['label']==label,'exact actual artifact stage');return check_info(x['metadata'],p)
  def marker(self,data,wait):
   x=self.special('appMarker');need(type(x) is dict and set(x)=={'wait','evidence'} and x['wait'] is wait,'exact actual marker phase');return x['evidence']
 return Actual,Replay
