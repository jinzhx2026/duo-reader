"""Two isolated checkouts, one case, no fixture. All diagnostics stay inside age."""
from pathlib import Path
import datetime as dt
import hashlib, json, os, re, shutil, signal, stat, subprocess as sp, sys, time

ROOT = Path(__file__).resolve().parent
CASE = 'DuoReaderUITests/LaunchInventoryTests/testShelfToInventory'
ARMS = {'A':'424469b7b4a09733fd23d20b23e11919241ff415', 'B':'fbc0e775c05521dbcf2e34fbdea294fbe5fb4008'}
MARKS = 'start launch gate tapReturned gateGone shelf inventoryTapReturned inventory end'.split()
SIM = ['xcrun','simctl']
OUT = Path('citation-proof')
BUNDLE = 'com.jin.duoreader'
MOV = '01-startup.mp4'
PROOF = Path('../sealed')
def need(v):
    if not v:
        raise ValueError('check failed')
def text(*args, timeout=30):
    return sp.check_output(args, timeout=timeout, text=True, stderr=sp.DEVNULL).strip()
def write(p,d):
    p.write_text(json.dumps(d,sort_keys=True,ensure_ascii=False,allow_nan=False))
def safe(p,limit):
    f = p.lstat()
    need(stat.S_ISREG(f.st_mode) and f.st_nlink == 1 and 0 < f.st_size <= limit)
    return p.read_bytes()
def rewrite(source, target, pairs):
    s = Path(source).read_text()
    for old,new in pairs:
        need(s.count(old)==1)
        s=s.replace(old,new)
    Path(target).write_text(s)
def prepare():
    dst=Path('DuoReaderUITests/LaunchInventoryTests.swift')
    need(not dst.exists() and not dst.is_symlink())
    shutil.copyfile(ROOT/dst.name,dst)
    rewrite('ci/record_phone_layout.py','ci/ab_record.py',[
        ('DuoReaderUITests/PhoneLayoutTests/testCategoriesAndPaper',CASE),
        ('("01-categories", "02-tools")','("01-startup",)'),
        ('/01-categories.start','/01-startup.start')])
    rewrite('ci/phone_decode.swift','ci/ab_decode.swift',
            [('["01-categories", "02-tools"]','["01-startup"]')])

def process_ids(raw,udid):
    return [int(p) for p,path in re.findall(r'(?m)^\s*(\d+)[ \t]+([^\n]+)$',raw)
            if '/Devices/'+udid+'/data/' in path and path.endswith('/DuoReader.app/DuoReader')]
def watch(xctest,udid,r):
    start=time.monotonic()
    series=r['pidTransitions']=[]
    try:
        while xctest.poll() is None:
            if time.monotonic()-start>365:
                r['harnessTimeout']=time.time()
                raise TimeoutError()
            try:
                pids=process_ids(text('/bin/ps','-ww','-axo','pid=,comm=',timeout=3),udid)
            except Exception:
                pids=None
            if not series or series[-1][1]!=pids:
                series.append([time.time(),pids])
            time.sleep(0.75)
    finally:
        if xctest.poll() is None:
            try:
                os.killpg(xctest.pid,signal.SIGINT)
                xctest.wait(timeout=35)
            except sp.TimeoutExpired:
                os.killpg(xctest.pid,signal.SIGKILL)
                xctest.wait(timeout=5)
        r['testEnd']=time.time()
        r['recorderExit']=xctest.returncode

def read_marks(data,r):
    files=list((data/'Containers/Data/Application').glob('*/Documents/phone-layout-*/01-startup.start'))
    if len(files)==1:
        r['markers']={k:float(safe(files[0].with_suffix('.'+k),48)) for k in MARKS
                      if files[0].with_suffix('.'+k).is_file()}
def shelf(udid,r):
    f=Path(text(*SIM,'get_app_container',udid,BUNDLE,'data'))/'tmp/shelf-events.tsv'
    need('/Devices/'+udid+'/data/' in str(f))
    rows=[]
    for line in safe(f,512000).decode().splitlines():
        p,_,t,v=line.split('\t',3)
        if r['start']-1 <= float(t) <= r['testEnd']+1:
            rows.append([int(p),float(t),v[:220]])
    r['audit']=rows[-180:]
def summary(r):
    j=json.loads(text('xcrun','xcresulttool','get','test-results','summary','--path',str(OUT/'Phone.xcresult')))
    r['summary']={k:j.get(k) for k in ('result','totalTestCount','passedTests','failedTests','skippedTests')}
    r['errors']=[s.get('failureText','')[:800] for s in j.get('testFailures',[])[:3]]
    r['lostConnection']=any('Lost connection to the application' in s for s in r['errors'])

def ips(p,udid,start,end,pids):
    if not re.fullmatch(r'DuoReader[-_].+\.ips',p.name) or not start<=p.lstat().st_mtime<=end:
        return
    raw=safe(p,12*1024**2).decode()
    meta,_,body=raw.partition('\n')
    j=json.loads(body)
    path=j.get('procPath','')
    if (j.get('procName')!='DuoReader' or j.get('bundleInfo',{}).get('CFBundleIdentifier')!=BUNDLE
        or not path.endswith('/DuoReader.app/DuoReader') or '/Devices/'+udid+'/data/' not in path
        or (pids and j.get('pid') not in pids)):
        return
    failure={k:j.get(k) for k in ('pid','procLaunch','captureTime','exception','termination','faultingThread')}
    frames=next((t.get('frames',[]) for t in j.get('threads',[]) if t.get('triggered')),[])
    failure['frames']=[str(v.get('symbol',''))[:120] for v in frames[:12]]
    failure['sha256']=hashlib.sha256(raw.encode()).hexdigest()
    return failure

def diagnostic(udid,data,r):
    start,end=r['start'],time.time()
    pids={v[0] for v in r.get('audit',[])} | {p for _,row in r['pidTransitions'] for p in (row or [])}
    r['ips']=[]
    for d in [Path.home()/'Library/Logs/DiagnosticReports',data/'Library/Logs/CrashReporter']:
        for f in d.glob('DuoReader*.ips'):
            if len(r['ips'])>=2: break
            try:
                item=ips(f,udid,start,end,pids)
                if item: r['ips'].append(item)
            except Exception:
                continue
    def stamp(t):
        return dt.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M:%S')
    predicate='process == "DuoReader" OR eventMessage CONTAINS[c] "com.jin.duoreader"'
    # Simulator logs only, no host-wide log collection. Scope to the test, before shutdown.
    r['logRange']=[stamp(start),stamp(r['testEnd']+1)]
    s=text(*SIM,'spawn',udid,'log','show','--style','compact','--start',r['logRange'][0],
           '--end',r['logRange'][1],'--predicate',predicate,timeout=20)
    rows=[v[:480] for v in s.splitlines()
          if re.search(r'\bDuoReader\[|com\.jin\.duoreader(?![.\w-])',v,re.I)
          and re.search(r'terminat|exited|exit status|crash|watchdog|fatal|exception|metal|GPU|jetsam|memory pressure|signal|killed',v,re.I)]
    r['logCount']=len(rows)
    r['terminationLines']=rows if len(rows)<=60 else rows[:30]+rows[-30:]

def ok(r):
    marks=r.get('markers',{})
    s=r.get('summary',{})
    return (r.get('recorderExit')==0 and r.get('decode') and not r.get('harnessTimeout')
        and set(marks)==set(MARKS) and all(marks[a]<=marks[b] for a,b in zip(MARKS,MARKS[1:]))
        and s==dict(result='Passed',totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0)
        and r.get('phone',{}).get('case')==CASE and r.get('display')
        and any(v[2]=='threshold-tap' for v in r.get('audit',[]))
        and [v['phase'] for v in r['events']]==['request','ready','released','result','stop','original']
        and r['events'][-1]['sha256']==r.get('sha256'))

def attempt(r,k,fn):
    try: fn()
    except Exception as e: r.setdefault('missing',{})[k]=type(e).__name__

def conclude(arm,r,udid,data):
    attempt(r,'markers',lambda:read_marks(data,r))
    attempt(r,'summary',lambda:summary(r))
    attempt(r,'audit',lambda:shelf(udid,r))
    def events():
        r['events']=[json.loads(x) for x in safe(OUT/'clips.jsonl',32768).splitlines()]
    attempt(r,'events',events)
    movie=OUT/MOV
    if movie.is_file():
        def keep():
            f=movie.lstat()
            need(stat.S_ISREG(f.st_mode) and f.st_nlink==1 and 0<f.st_size<=1024**3)
            dest=PROOF/(arm+'.mp4')
            shutil.copyfile(movie,dest)
            h=hashlib.sha256()
            with dest.open('rb') as src:
                for b in iter(lambda:src.read(1024**2),b''): h.update(b)
            r['sha256']=h.hexdigest()
        attempt(r,'video',keep)
        def decode():
            pts=text('xcrun','swift','ci/ab_decode.swift',timeout=80)
            need('DECODED 01-startup ' in pts)
            r['decode']=pts.splitlines()[-1]
            (PROOF/(arm+'.pts')).write_text(pts+'\n')
        attempt(r,'decode',decode)
    r['pass']=bool(ok(r))
    if not r['pass']:
        attempt(r,'termination',lambda:diagnostic(udid,data,r))

def run(arm):
    r={'arm':arm,'product':ARMS[arm],'pass':False,'stage':'source','events':[]}
    udid=None
    try:
        need(text('git','rev-parse','HEAD')==ARMS[arm] and not text('git','status','--porcelain'))
        prepare()
        r['tools']=[text('xcodebuild','-version'),text('xcrun','--sdk','iphonesimulator','--show-sdk-version')]
        r['stage']='device'
        u=text('python3','-B','ci/record_phone_layout.py','create',timeout=120)
        need(re.fullmatch('[0-9A-Fa-f-]{36}',u))
        udid=r['udid']=os.environ['PHONE_UDID']=u
        r['stage']='generate'
        sp.run(['xcodegen','generate'],check=True,timeout=45)
        r['stage']='build'
        sp.run(['xcodebuild','build-for-testing','-quiet','-scheme','DuoReader','-project','DuoReader.xcodeproj',
                '-destination','platform=iOS Simulator,id='+udid,'-configuration','Debug','-derivedDataPath','build',
                'IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-'],check=True,timeout=300)
        runs=list(Path('build/Build/Products').glob('DuoReader*.xctestrun'))
        need(len(runs)==1 and runs[0].name=='DuoReader_iphonesimulator27.3-arm64.xctestrun')
        r['stage']='boot'
        sp.run([*SIM,'boot',udid],timeout=60)
        text(*SIM,'bootstatus',udid,'-b',timeout=130)
        sys.path.insert(0,str(Path('ci').resolve()))
        import record_phone_layout as ph
        devs=json.loads(text(*SIM,'list','devices','-j'))['devices']
        d=ph.confirm(devs,udid,'com.apple.CoreSimulator.SimDeviceType.iPhone-17',
                     text(*SIM,'getenv',udid,'SIMULATOR_MODEL_IDENTIFIER'),text(*SIM,'getenv',udid,'SIMULATOR_RUNTIME_VERSION'))
        data=Path(d['dataPath'])
        need(data.is_dir() and '/Devices/'+udid+'/data' in str(data))
        apps=text(*SIM,'listapps',udid)
        need(BUNDLE not in apps)
        r['stage']='native'
        r['start']=time.time()
        r['pidTransitions']=[]
        try:
            proc=sp.Popen(['python3','-B','ci/ab_record.py',str(runs[0])],start_new_session=True)
            watch(proc,udid,r)
        finally:
            r.setdefault('testEnd',time.time())
            def panel():
                r['phone']=json.loads(safe(OUT/'phone.json',8192))
                r['display']=safe(OUT/'displays.txt',65536).decode()
            attempt(r,'panel',panel)
            conclude(arm,r,udid,data)
    except Exception as e:
        r['error']=type(e).__name__
        r['pass']=False
    finally:
        if udid:
            r['cleanupBegins']=time.time()
            attempt(r,'shutdown',lambda:text(*SIM,'shutdown',udid,timeout=60))
            attempt(r,'delete',lambda:text(*SIM,'delete',udid,timeout=60))
        if 'shutdown' in r.get('missing',{}): r['pass']=False
        write(PROOF/(arm+'.json'),r)
    return r['pass']

def seal(outcome,run_id,head):
    sys.path.insert(0,str(Path('ci/d09').resolve()))
    import seal as archive
    reports=[json.loads(safe(PROOF/(a+'.json'),512000)) for a in ARMS]
    passed=all(r['arm']==a and r['product']==ARMS[a] and r['pass'] and ok(r) for a,r in zip(ARMS,reports))
    if passed:
        a,b=reports
        passed=(a['udid']!=b['udid'] and a['cleanupBegins']<b['start']
                and all(a['phone'][k]==b['phone'][k] for k in ('kind','runtime','ios','model','pixels'))
                and not any('shutdown' in r.get('missing',{}) for r in reports))
    need(outcome=='fail' or passed)
    archive.ALLOWED=tuple(a+s for a in ARMS for s in ('.json','.mp4','.pts'))
    archive.pack(PROOF,sys.stdout.buffer,outcome,run_id,head)

if __name__=='__main__':
    if sys.argv[1] in ARMS:
        sys.exit(0 if run(sys.argv[1]) else 1)
    need(sys.argv[1]=='seal')
    seal(*sys.argv[2:])
