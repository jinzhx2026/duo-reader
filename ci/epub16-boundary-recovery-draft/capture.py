"""Dormant exact EPUB16 target recorder boundary observations; no native on import."""
import hashlib,json,math,os,re,signal,stat,struct,subprocess as sp,sys,tempfile,time,types,uuid,zlib
from pathlib import Path
FOLDER='ci/epub16-boundary-recovery-draft'
BOOT='ci/epub-targeted-boot-retry-draft/boot_retry.py';BOOT_SHA='58c3da196816bf4e36c15c0d5792a329dc16621e93334cedbba34e2fead45de3'
OLD_RUNNER='41383b5bee414d22756de0e6e478e3b4567ee8e5f3e81dbb543b7d615baa7ea4'
NEW_RUNNER='26478016cf50e63762dd21271fab04e1690af759e313ab3bc215a61c2760725f'
OLD_RECEIPT='ci/epub-targeted-boot-receipt-draft/receipt.py';OLD_RECEIPT_SHA='4f3cd1f2f0fafef3863c5d780db67e1d311487a19ffd2b61abea29011ec455a8'
STEM='01-epub16-return';CASE='DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndTargetedReopen'
AUDIT='recorder-boundary.jsonl';PRE='boundary-before.png';POST='boundary-after.png';PNG_LIMIT=16<<20;AUDIT_LIMIT=32<<10
PHASES=('spawn','ready','before-begin','before-end','release-before','release-after','result','after-begin','after-end','sigint','exit','owned-group-absent')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def exact(repo,n,pin):
    p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==pin and raw==sp.check_output(['git','--no-replace-objects','-C',str(repo),'show','HEAD:'+n],timeout=120),'exact boundary source');return raw
def module(repo,n,pin):
    m=types.ModuleType('epub16_boundary_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n,pin),m.__file__,'exec'),m.__dict__);return m
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def private(root):need(root.resolve()==root and root.is_dir() and root.stat().st_mode&0o077==0,'private output directory')
def identity(uid,display):
    need(type(uid) is str and str(uuid.UUID(uid)).upper()==uid and type(display) is str and re.fullmatch(r'[0-9]+',display),'exact recorder identity')
def stamp(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns

def stable_file(root,name,limit,*,normalize=False):
    p=root/name;need(p.resolve()==p and p.is_relative_to(root),'unsafe evidence path');private(root)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.geteuid() and 0<a.st_size<=limit,'unsafe owned evidence')
        if normalize and a.st_mode&0o077:os.fchmod(f.fileno(),0o600)
        b=os.fstat(fd);need(stamp(a)==stamp(b) and b.st_mode&0o077==0,'private unchanged evidence')
        digest=hashlib.sha256();count=0
        while True:
            chunk=f.read(1<<20)
            if not chunk:break
            count+=len(chunk);need(count<=limit,'bound');digest.update(chunk)
        c=os.fstat(fd);d=p.lstat();need(count==a.st_size and stamp(a)==stamp(c)==stamp(d) and b.st_ctime_ns==c.st_ctime_ns==d.st_ctime_ns and c.st_nlink==d.st_nlink==1 and c.st_mode==d.st_mode==b.st_mode,'evidence changed')
        return dict(bytes=count,sha256=digest.hexdigest())
def png(root,name,pixels,*,normalize=False):
    d=stable_file(root,name,PNG_LIMIT,normalize=normalize);raw=(root/name).read_bytes();need(len(raw)==d['bytes'] and sha(raw)==d['sha256'] and raw[:8]==b'\x89PNG\r\n\x1a\n','exact PNG bytes');p=8;types=[]
    while p<len(raw):
        need(p+12<=len(raw),'truncated PNG');n,tag=struct.unpack_from('>I4s',raw,p);end=p+12+n;need(end<=len(raw),'truncated PNG chunk');data=raw[p+8:p+8+n];need(zlib.crc32(tag+data)&0xffffffff==struct.unpack_from('>I',raw,p+8+n)[0],'PNG CRC')
        if not types:
            need(tag==b'IHDR' and n==13 and list(struct.unpack_from('>II',data))==pixels,'PNG display dimensions')
        types.append(tag);p=end
        if tag==b'IEND':need(n==0 and p==len(raw),'PNG trailing bytes');break
    need(types.count(b'IHDR')==types.count(b'IEND')==1 and b'IDAT' in types and types[-1]==b'IEND','PNG required chunks');return d
class Audit:
    def __init__(self,root,uid,display):
        private(root);identity(uid,display);self.root=root;self.uid=uid;self.display=display;self.count=0
        self.fd=os.open(root/AUDIT,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    def write(self,phase,**fields):
        need(self.count<len(PHASES) and phase==PHASES[self.count],'audit sequence');self.count+=1
        row=canonical(dict(phase=phase,uid=self.uid,display=self.display,epoch=time.time(),monotonic_ns=time.monotonic_ns(),**fields))+b'\n';need(len(row)<=2048,'bounded audit row');need(os.write(self.fd,row)==len(row),'audit write');os.fsync(self.fd)
    def close(self):os.close(self.fd)
def group_absent(pid):
    end=time.monotonic()+3
    while True:
        try:os.killpg(pid,0)
        except ProcessLookupError:return True
        if time.monotonic()>=end:return False
        time.sleep(.05)
def kill_owned(proc):
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    proc.wait(timeout=5);need(group_absent(proc.pid),'owned capture group not reaped')
def screenshot(io,screen,name,root,pixels,proc,test):
    need(proc.poll() is None and test.poll() is None and not os.path.lexists(root/name),'boundary capture not active/fresh')
    # Exact native screenshot help must be checked on Mac before activation;
    # unsupported display selection is failure, not a different display fallback.
    shot=sp.Popen([*io,'screenshot','--display='+screen,str(root/name)],stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
    try:
        shot.wait(timeout=7);need(shot.returncode==0 and group_absent(shot.pid),'native boundary screenshot failed')
    except BaseException:
        kill_owned(shot);raise
    need(proc.poll() is None and test.poll() is None,'boundary capture interrupted');return png(root,name,pixels,normalize=True)
def clip(rec,name,io,screen,test,start):
    root=rec.OUT.resolve();uid=os.environ['PHONE_UDID'];identity(uid,screen);need(name==STEM and list(io)==['xcrun','simctl','io',uid],'exact single native recorder');private(root)
    phone=json.loads((root/'phone.json').read_bytes());need(phone['udid']==uid and phone['display']==screen and phone['case']==CASE and phone['pixels']==[1206,2622],'exact current phone')
    movie=root/(name+'.mp4');log=root/(name+'.log');need(not os.path.lexists(movie),'fresh original');audit=Audit(root,uid,screen);proc=None;alive=False;end=None
    try:
        rec.event(name,'request',display=screen,codec='hevc',runner=float(start.read_text()))
        with log.open('x') as stream:
            proc=sp.Popen([*io,'recordVideo','--display='+screen,'--codec=hevc',str(movie)],stdout=stream,stderr=sp.STDOUT,env=dict(os.environ,NSUnbufferedIO='YES'),start_new_session=True)
            try:
                audit.write('spawn');deadline=time.monotonic()+32
                while 'Recording started' not in log.read_text(errors='replace'):
                    need(proc.poll() is None and test.poll() is None and time.monotonic()<deadline,'recorder not ready');time.sleep(.1)
                rec.event(name,'ready');audit.write('ready');time.sleep(.8)
                audit.write('before-begin');d=screenshot(io,screen,PRE,root,phone['pixels'],proc,test);audit.write('before-end',file=PRE,**d)
                need(proc.poll() is None and test.poll() is None,'exited before action');audit.write('release-before');rec.ack(start);rec.event(name,'released');audit.write('release-after')
                end=rec.wait_for(test,start.parent,name+'.end',start.stat().st_mtime);rec.event(name,'result',runner=float(end.read_text()));audit.write('result');time.sleep(.8)
                audit.write('after-begin');d=screenshot(io,screen,POST,root,phone['pixels'],proc,test);audit.write('after-end',file=POST,**d)
            finally:
                alive=proc.poll() is None
                if alive:
                    if audit.count==PHASES.index('sigint'):audit.write('sigint')
                    try:os.killpg(proc.pid,signal.SIGINT)
                    except ProcessLookupError:alive=False
                try:proc.wait(timeout=40)
                except sp.TimeoutExpired:kill_owned(proc)
                if audit.count==PHASES.index('exit'):audit.write('exit',code=proc.returncode)
                absence=group_absent(proc.pid)
                if not absence:kill_owned(proc)
                if absence and audit.count==PHASES.index('owned-group-absent'):audit.write('owned-group-absent')
                rec.event(name,'stop',alive=alive,exit=proc.returncode,size=movie.stat().st_size if movie.exists() else 0)
                if movie.exists():stable_file(root,movie.name,1<<30,normalize=True)
                need(absence,'original recorder group not absent on normal exit')
        need(alive and proc.returncode==0 and audit.count==len(PHASES) and end is not None,'incomplete original recording boundary');rec.ack(end)
    finally:audit.close()
def verify(repo,out):
    root=Path(out).resolve();private(root);phone=json.loads((root/'phone.json').read_bytes());uid=phone['udid'];display=phone['display'];identity(uid,display);need(phone['pixels']==[1206,2622] and phone['case']==CASE,'boundary exact target')
    stable_file(root,AUDIT,AUDIT_LIMIT);raw=(root/AUDIT).read_bytes();need(len(raw)<=AUDIT_LIMIT,'audit bound')
    rows=[json.loads(line) for line in raw.splitlines()];need(b''.join(canonical(x)+b'\n' for x in rows)==raw and [x['phase'] for x in rows]==list(PHASES),'exact canonical boundary sequence')
    for x in rows:
        phase=x['phase'];extra={'file','bytes','sha256'} if phase in ('before-end','after-end') else {'code'} if phase=='exit' else set()
        need(set(x)=={'phase','uid','display','epoch','monotonic_ns'}|extra and x['uid']==uid and x['display']==display and type(x['epoch']) in (int,float) and math.isfinite(x['epoch']) and x['epoch']>0 and type(x['monotonic_ns']) is int and x['monotonic_ns']>=0,'boundary identity/timing')
        if extra=={'file','bytes','sha256'}:
            n=PRE if phase=='before-end' else POST;need(x['file']==n and {k:x[k] for k in ('bytes','sha256')}==png(root,n,phone['pixels']),'boundary file binding')
        if phase=='exit':need(type(x['code']) is int and x['code']==0,'normal recording exit')
    need(all(a['monotonic_ns']<b['monotonic_ns'] and a['epoch']<=b['epoch'] for a,b in zip(rows,rows[1:])),'boundary timing order')
    for a,b in zip(rows,rows[1:]):need(abs((b['epoch']-a['epoch'])-(b['monotonic_ns']-a['monotonic_ns'])/1e9)<.5,'host clock disagreement')
    clips=[json.loads(s) for s in (root/'clips.jsonl').read_bytes().splitlines()];need([x['phase'] for x in clips]==['request','ready','released','result','stop','original'] and all(x['clip']==STEM for x in clips),'original boundary handshake')
    a={x['phase']:x['epoch'] for x in rows};m={x['phase']:x['monotonic_ns'] for x in rows};c={x['phase']:x['epoch'] for x in clips}
    for first,last,bound in (('spawn','ready',34),('before-begin','before-end',12),('after-begin','after-end',12),('sigint','exit',41),('exit','owned-group-absent',3.5)):
        need(0<(m[last]-m[first])/1e9<=bound,'bounded boundary phase')
    need(c['request']<=a['spawn']<=c['ready']<=a['ready']<=a['before-begin']<=a['before-end']<=a['release-before']<=c['released']<=a['release-after']<=c['result']<=a['result']<=a['after-begin']<=a['after-end']<=a['sigint']<=a['exit']<=a['owned-group-absent']<=c['stop']<=c['original'],'boundary original epoch binding')
    return None

def run_source(repo):
    b=module(repo,BOOT,BOOT_SHA);raw=b.run_source(repo);need(sha(raw)==OLD_RUNNER,'exact original boot runner');text=raw.decode();old='python3 -I -B ci/epub-targeted-resume-draft/target.py record "$1"';new='python3 -I -B '+FOLDER+'/capture.py record "$1"';need(text.count(old)==1,'exact single record step');result=text.replace(old,new).encode();need(sha(result)==NEW_RUNNER,'exact derived boundary runner');return result
def record(repo,bundle):
    b=module(repo,BOOT,BOOT_SHA);b.context(repo);t=b.module(repo,b.TARGET);sys.path.insert(0,str(repo/'ci'))
    import record_phone_layout as phone,record_shelf76 as rec
    need(sha((repo/'ci/record_shelf76.py').read_bytes())==t.RECORDER_POST and phone.clip is rec.clip,'exact prepared recording shim')
    old=phone.clip;phone.clip=lambda *args:clip(rec,*args)
    try:t.record(repo,bundle)
    finally:phone.clip=old;sys.path.pop(0)
def disposable(repo):
    b=module(repo,BOOT,BOOT_SHA);b.context(repo);t=b.module(repo,b.TARGET);t.pin_clean(repo);need(not b.git(repo,'status','--short','--untracked-files=all') and not os.path.lexists(repo/'citation-proof'),'fresh disposable source');raw=run_source(repo)
    old=os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix='epub16-boundary-') as folder:
            top=Path(folder).resolve();bound=top/'bound';bound.mkdir(mode=0o700);runner=top/'run.sh';runner.write_bytes(raw);h=t.helper(repo);sp.run(['bash',str(runner),'--resume-hevc'],cwd=repo,env=dict(os.environ,**{h.ENV:str(bound)}),check=True)
        out=repo/'citation-proof';row=t.cleanup(repo);phone=json.loads((out/'phone.json').read_bytes());need(phone['udid']==row['udid'],'same cleaned phone');b.verify_boot((out/'run.log').read_bytes(),phone['udid']);verify(repo,out)
    finally:os.umask(old)
if __name__=='__main__':
    need(len(sys.argv)==3 and sys.argv[1]=='record','explicit recorder mode');record(Path.cwd().resolve(),sys.argv[2])
