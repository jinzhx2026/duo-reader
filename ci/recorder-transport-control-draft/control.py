"""Dormant isolated synthetic recorder transport control; no product or native on import."""
import ast,argparse,hashlib,json,math,os,re,shlex,signal,stat,subprocess as sp,sys,time,types,uuid
from pathlib import Path
FOLDER='ci/recorder-transport-control-draft';STEM='01-recorder-transport';CASE='RecorderTransportUITests/RecorderTransportTests/testStaticMotionTransport';BUNDLE='com.jin.recordertransport.control';SCOPE='synthetic-recorder-transport-only';VERSION='RECORDER-TRANSPORT-DIAG-1';KIND='native-hevc-transport-control'
AUDIT='recorder-transport.jsonl';PHASES=('spawn','ready','release-before','release-after','result','sigint','exit','owned-group-absent')
MARKS=('control-ready','static-a-begin','static-a-end','motion-a-tap','motion-a-complete','static-b-begin','static-b-end','motion-b-tap','motion-b-complete','static-c-begin','static-c-end','control-complete')
FIX={'Surface.swift':'87261b10b9255d209aa64f183497fc854c153efdf37df8da41440c8a8174b201','TransportTests.swift':'e82472a0ce48ddb1d535e4dbef1ffa5049a7fd10e5bf858fc6e6a003d07a950a','project.yml':'9b374232c8504aeefda027622ff4faa488b7ef0ff160e9355d91eb60548f4386'}
PINS={'ci/record_phone_layout.py':'66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9','ci/record_shelf76.py':'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c','ci/phone_decode.swift':'b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5','ci/d09_original_gate.py':'fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a','ci/original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5','ci/d09/d09.py':'af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22','ci/start-ab/ab.py':'9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2','ci/cancel-decoder-preflight-draft/decoder.py':'26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710','ci/epub16-boundary-recovery-draft/capture.py':'b85f478918d33d2093cd783e296c0a8d7e22691746c9b8439e87f0c9226dc9b4','ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317'}
REC='ci/record_shelf76.py';PHONE='ci/record_phone_layout.py';DEC='ci/phone_decode.swift';BOUNDARY='ci/epub16-boundary-recovery-draft/capture.py';GATE='ci/d09_original_gate.py';HELPER='ci/cancel-decoder-preflight-draft/decoder.py';AB='ci/start-ab/ab.py';STRUCT='ci/archive-live-generated-v5-draft/structural.py'
DEC_POST='1500f7fe752b6f3e7ff689224a5d8e484249552621fbc3efdca8a567670f8a8d';REC_POST='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02';CLIP_POST='eff594e36b1e3952b4fa9837a8503cf63e7370eb548e1c170b01b1723e02db10'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,pin):
    p=repo/n;raw=git(repo,'show','HEAD:'+n);need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==pin and p.read_bytes()==raw,'exact transport source '+n);return raw
def module(repo,n,raw=None):
    m=types.ModuleType('transport_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n,PINS[n]) if raw is None else raw,m.__file__,'exec'),m.__dict__);return m
def once(s,a,b):need(s.count(a)==1,'exact transport anchor');return s.replace(a,b)
def rec_source(repo):
    s=exact(repo,REC,PINS[REC]).decode();s=once(s,'event(name, "request", display=screen, runner=float(start.read_text()))','event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))');return once(s,'"--codec=h264"','"--codec=hevc"').encode()
def dec_source(repo):
    s=exact(repo,DEC,PINS[DEC]).decode();s=once(s,'["01-categories", "02-tools"]',json.dumps([STEM]));return once(s,'kCVPixelFormatType_32BGRA','kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange').encode()
def clip_source(repo):
    raw=exact(repo,BOUNDARY,PINS[BOUNDARY]).decode();nodes=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=='clip'];need(len(nodes)==1,'exact original owned clip');s=ast.get_source_segment(raw,nodes[0]);s=once(s,"                audit.write('before-begin');d=screenshot(io,screen,PRE,root,phone['pixels'],proc,test);audit.write('before-end',file=PRE,**d)\n",'');s=once(s,"                audit.write('after-begin');d=screenshot(io,screen,POST,root,phone['pixels'],proc,test);audit.write('after-end',file=POST,**d)\n",'');return s.encode()
def source(repo):
    repo=Path(repo).resolve();fixtures={n:exact(repo,FOLDER+'/'+n,h) for n,h in FIX.items()};[exact(repo,n,h) for n,h in PINS.items()];rec=rec_source(repo);dec=dec_source(repo);clip=clip_source(repo);need((sha(rec),sha(dec),sha(clip))==(REC_POST,DEC_POST,CLIP_POST),'derived transport source pins');return fixtures,rec,dec

def stage(repo,work):
    fixtures,rec,dec=source(repo);work=Path(work).absolute();need(work.parent.resolve()==work.parent and not os.path.lexists(work) and not work.is_relative_to(Path(repo).resolve()),'fresh isolated work');work.mkdir(mode=0o700);(work/'ci').mkdir(mode=0o700);out=work/'citation-proof';out.mkdir(mode=0o700)
    for n,b in {**fixtures,REC:rec,DEC:dec,PHONE:exact(repo,PHONE,PINS[PHONE])}.items():
        p=work/n;p.write_bytes(b);p.chmod(0o600)
    return out

def derived(repo):
    b=module(repo,BOUNDARY);raw=clip_source(repo);need(sha(raw)==CLIP_POST,'exact owned diagnostic clip');b.STEM=STEM;b.CASE=CASE;b.AUDIT=AUDIT;b.PHASES=PHASES;exec(compile(raw,str(repo/BOUNDARY),'exec'),b.__dict__);return b

def helper(repo):
    raw=exact(repo,HELPER,PINS[HELPER]).decode();raw=once(raw,'SOURCE_SHA = "8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"','SOURCE_SHA = "'+DEC_POST+'"');return module(repo,HELPER,raw.encode())

def wait_marker(test,folder,pattern,since):
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        paths=[p for p in folder.glob(pattern) if p.stat().st_mtime>=since];need(len(paths)<=1,'multiple diagnostic markers')
        if paths:need(paths[0].resolve()==paths[0] and paths[0].is_file(),'unsafe marker');return paths[0]
        need(test.poll() is None,'diagnostic XCTest exited before marker');time.sleep(.1)
    raise TimeoutError('diagnostic marker deadline')

def record(repo,work,bundle,uid):
    b=derived(repo);sys.path.insert(0,str(work/'ci'))
    import record_phone_layout as phone,record_shelf76 as rec
    need(sha((work/REC).read_bytes())==REC_POST and sha((work/PHONE).read_bytes())==PINS[PHONE] and phone.clip is rec.clip,'exact prepared recorder')
    need(os.environ.get('PHONE_UDID')==uid,'exact currently owned device')
    phone.CASE=CASE;phone.NAMES=(STEM,)
    def wait(test,folder,pattern,since):
        if pattern=='*/Documents/phone-layout-*/01-categories.start':pattern='*/Documents/phone-layout-*/'+STEM+'.start'
        return wait_marker(test,folder,pattern,since)
    phone.wait_for=wait;rec.wait_for=wait_marker;phone.clip=lambda *args:b.clip(rec,*args)
    sys.argv=['record_phone_layout.py',str(bundle)]
    try:phone.main()
    finally:
        p=work/'citation-proof'/(STEM+'.mp4')
        if p.is_file():rec.event(STEM,'original',sha256=b.stable_file(p.parent,p.name,1<<30,normalize=True)['sha256'])

def num(x):need(type(x) in (int,float) and math.isfinite(x),'finite diagnostic clock');return x

def marks(raw):
    rows=[]
    for line in raw.decode('utf8','strict').splitlines():
        m=re.fullmatch(r'TRANSPORT ('+'|'.join(MARKS)+r') ([0-9.]+) ([0-9.]+)',line)
        if m:rows.append((m[1],float(m[2]),float(m[3])))
    need(tuple(n for n,*_ in rows)==MARKS and all(math.isfinite(x) and x>0 for row in rows for x in row[1:]),'exact actual diagnostic phases')
    need(all(a[1]<b[1] and a[2]<b[2] and abs((b[1]-a[1])-(b[2]-a[2]))<.5 for a,b in zip(rows,rows[1:])),'actual diagnostic wall/uptime order')
    r={n:(e,u) for n,e,u in rows}
    for s in ('a','b','c'):need(5<=r['static-'+s+'-end'][1]-r['static-'+s+'-begin'][1]<=12,'actual deliberate static interval')
    for s in ('a','b'):need(9<=r['motion-'+s+'-complete'][1]-r['motion-'+s+'-tap'][1]<=25,'actual bounded motion state transition')
    return rows

def interval(rows,events,pts):
    need([x.get('phase') for x in events]==['request','ready','released','result','stop','original'] and all(x.get('clip')==STEM for x in events),'exact original handshake');t=[num(x['epoch']) for x in events];first=num(events[0]['runner']);end=num(events[3]['runner']);a,b=rows[1][1],rows[-1][1]
    need(rows[0][1]<=first<=t[0]<=t[1]<=t[2]<=a<=b<=end<=t[3]<=t[4]<=t[5] and 0<=t[4]-t[0]<=100,'bounded actual control recording window')
    need(len(pts)>1 and -.01<=pts[0]<=1 and pts[-1]-pts[0]>=max(b-a,end-t[2])-2 and pts[-1]-pts[0]<=t[4]-t[0]+5,'original diagnostic span does not cover actual control actions')
    return dict(span=pts[-1]-pts[0],required=max(b-a,end-t[2])-2)

def motion_events(raw,rows):
    def unique(pairs):
        d={}
        for k,v in pairs:need(k not in d,'duplicate motion journal key');d[k]=v
        return d
    a=[json.loads(x,object_pairs_hook=unique) for x in raw.splitlines()];need([x.get('event') for x in a]==['moving-a-start','moving-a-removed','moving-b-start','moving-b-removed'],'exact actual app motion journal');r={n:(e,u) for n,e,u in rows};m={}
    for x in a:
        need(set(x)=={'event','epoch','uptime'} and num(x['epoch'])>0 and num(x['uptime'])>0,'actual app motion clock');m[x['event']]=x
    need(all(x['epoch']<y['epoch'] and x['uptime']<y['uptime'] and abs((y['epoch']-x['epoch'])-(y['uptime']-x['uptime']))<.5 for x,y in zip(a,a[1:])),'actual app motion clock order')
    for s in ('a','b'):
        start,end=m['moving-'+s+'-start'],m['moving-'+s+'-removed'];tap,complete=r['motion-'+s+'-tap'],r['motion-'+s+'-complete'];need(tap[0]<=start['epoch']<end['epoch']<=complete[0] and tap[1]<=start['uptime']<end['uptime']<=complete[1] and 9<=end['uptime']-start['uptime']<=20,'actual SwiftUI animation removed within XCTest action')
    return {s:m['moving-'+s+'-removed']['uptime']-m['moving-'+s+'-start']['uptime'] for s in ('a','b')}

def collect_motion(repo,work,out,uid):
    root=Path(sp.check_output(['xcrun','simctl','get_app_container',uid,BUNDLE,'data'],text=True,timeout=30).strip());need(root.resolve()==root and root.is_dir() and '/Devices/'+uid+'/data/Containers/Data/Application/' in str(root) and str(uuid.UUID(root.name)).upper()==root.name.upper(),'exact current synthetic app container');g=module(repo,GATE);p=root/'tmp/transport-motion.jsonl';need(p.resolve()==p,'exact motion journal source');raw=g.d09.evidence_file(p,4096);dest=out/'motion.jsonl'
    with dest.open('xb') as f:f.write(raw)
    dest.chmod(0o600);need(g.d09.evidence_file(p,4096)==raw,'stable actual motion journal')

def invocation(log,phone):
    commands=[]
    for line in log.decode('utf8','strict').splitlines():
        line=line.strip()
        if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',line):
            x=shlex.split(line)
            if Path(x[0]).name=='xcodebuild' and x[1:2]==['test-without-building']:commands.append(x)
    need(len(commands)==1,'one actual diagnostic invocation');x=commands[0];need([v for v in x if v.startswith('-only-testing:')]==['-only-testing:'+CASE],'exact diagnostic invocation case')
    for k,v in (('-destination','platform=iOS Simulator,id='+phone['udid']),('-parallel-testing-enabled','NO')):need(x.count(k)==1 and x[x.index(k)+1]==v,'exact diagnostic invocation device')
    for k,v in (('-xctestrun','RecorderTransport_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):need(x.count(k)==1 and Path(x[x.index(k)+1]).name==v,'exact diagnostic invocation source plan')

def audit(raw,events,phone):
    rows=[json.loads(x) for x in raw.splitlines()];need(b''.join(canonical(x)+b'\n' for x in rows)==raw and [x['phase'] for x in rows]==list(PHASES),'exact transport audit')
    for x in rows:
        extra={'code'} if x['phase']=='exit' else set();need(set(x)=={'phase','uid','display','epoch','monotonic_ns'}|extra and x['uid']==phone['udid'] and x['display']==phone['display'] and num(x['epoch'])>0 and type(x['monotonic_ns']) is int and x['monotonic_ns']>=0,'actual owned recorder audit');
        if extra:need(type(x['code']) is int and x['code']==0,'normal original recorder exit')
    need(all(a['epoch']<=b['epoch'] and a['monotonic_ns']<b['monotonic_ns'] and abs((b['epoch']-a['epoch'])-(b['monotonic_ns']-a['monotonic_ns'])/1e9)<.5 for a,b in zip(rows,rows[1:])),'actual recorder clock order')
    a={x['phase']:x['epoch'] for x in rows};e={x['phase']:x['epoch'] for x in events};m={x['phase']:x['monotonic_ns'] for x in rows};need(all(0<(m[y]-m[x])/1e9<=limit for x,y,limit in (('spawn','ready',34),('sigint','exit',41),('exit','owned-group-absent',3.5))),'bounded actual owned recording phases');need(e['request']<=a['spawn']<=e['ready']<=a['ready']<=a['release-before']<=e['released']<=a['release-after']<=e['result']<=a['result']<=a['sigint']<=a['exit']<=a['owned-group-absent']<=e['stop']<=e['original'],'actual owned recorder boundary')

def build_pins(work,plan):
    b=work/'build/Build/Products/Debug-iphonesimulator';paths={'app':b/'RecorderTransport.app/RecorderTransport','plugin':b/'RecorderTransportUITests-Runner.app/PlugIns/RecorderTransportUITests.xctest/RecorderTransportUITests','runner':b/'RecorderTransportUITests-Runner.app/RecorderTransportUITests-Runner','plan':plan};out={}
    for n,p in paths.items():
        need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and 0<p.stat().st_size<=64<<20,'exact diagnostic built artifact');out[n]=sha(p.read_bytes())
    return out

def objects(repo,out):
    g=module(repo,GATE);g.CLIPS=(STEM,);g.CASES={CASE};raw=lambda n,limit:g.d09.evidence_file(out/n,limit);obj=lambda n,limit:g.d09.read_json(out/n,limit);return g,raw,obj

def analyze(repo,out):
    g,raw,obj=objects(repo,out);need({p.name for p in out.iterdir() if p.suffix.lower() in ('.mp4','.mov','.m4v')}=={STEM+'.mp4'},'one original only');phone=obj('phone.json',4096);screen=g.read_phone(out,CASE);summary=obj('summary.json',2<<20);s=exact(repo,STRUCT,PINS[STRUCT]).decode();s=once(s,"all(v=='DuoReaderUITests' for v in labels)","all(v=='RecorderTransportUITests' for v in labels)");st=module(repo,STRUCT,s.encode());st.CASE=CASE;st.actual_tests(raw('native-tests.json',2<<20),summary,dict(phone,name='PhoneLayout'))
    boot=obj('boot.json',64<<10);steps=boot.get('bootSteps',[]);need(boot.get('uid')==phone['udid'] and boot.get('stage')=='boot-freshness' and [x.get('step') for x in steps]==['command','status','list','model','runtime','freshness'] and all(x.get('status')=='ok' and x.get('code')==0 for x in steps[1:]) and steps[0].get('status') in ('ok','nonzero'),'exact diagnostic boot');clean=obj('cleanup.json',4096);need(clean.get('uid')==phone['udid'] and clean.get('cleanupConfirmed') is True and not ({'shutdown','delete','cleanupVerify'}&set(clean.get('missing',{}))),'exact cleaned dedicated phone');digests=g.original_events(out,screen);events=[json.loads(x,object_pairs_hook=g.d09.unique_pairs) for x in raw('clips.jsonl',128<<10).splitlines()];need(clean['cleanupBegins']>=events[-2]['epoch'],'cleanup before original stop')
    audit(raw(AUDIT,32<<10),events,phone);log=raw('run.log',8<<20);invocation(log,phone);rows=marks(log);motions=motion_events(raw('motion.jsonl',4096),rows);text=log.decode();need(b'Recording started' in raw(STEM+'.log',1<<20),'actual recorder ready');bind=re.findall(r'^D09 DECODER_PREFLIGHT_OK (\{[^\n]+\})$',text,re.M);ran=re.findall(r'^D09 PREFLIGHT_DECODER_EXECUTED (\{[^\n]+\})$',text,re.M);need(len(bind)==len(ran)==1 and json.loads(bind[0])==json.loads(ran[0]) and text.index('D09 DECODER_PREFLIGHT_OK ')<text.index('TRANSPORT control-ready ')<text.index('TRANSPORT control-complete ')<text.index('D09 PREFLIGHT_DECODER_EXECUTED '),'exact decoder binding/order');binding=json.loads(bind[0]);need(set(binding)=={'source_sha256','toolchain_sha256','binary_sha256'} and binding['source_sha256']==DEC_POST and binding['toolchain_sha256']==sha(raw('toolchain.txt',1024)) and re.fullmatch(r'[a-f0-9]{64}',binding['binary_sha256']),'exact decoder source/toolchain/binary')
    pins=obj('build-pins.json',4096);need(set(pins)=={'app','plugin','runner','plan'} and all(type(v) is str and re.fullmatch(r'[a-f0-9]{64}',v) for v in pins.values()),'diagnostic binary pins');report=dict(version=VERSION,kind=KIND,scope=SCOPE,productAcceptance='not-evaluated',visualReview='pending',udid=phone['udid'],case=CASE,original=dict(bytes=digests[STEM][0],sha256=digests[STEM][1]),decoder=binding,checks={},metrics={'motionSeconds':motions})
    p=out/(STEM+'.mp4');table=g.raw_table.read(p);report['metrics'].update(rawCount=table['count'],rawUnique=len(set(table['compositionPTS'])),required=max(rows[-1][1]-rows[1][1],events[3]['runner']-events[2]['epoch'])-2);need(table['pixels']==g.PIXELS and table['codec'] in ('hvc1','hev1'),'exact raw HEVC identity')
    pts=None
    try:pts=g.decoder_rows(raw('pts.txt',4<<20))[STEM];report['checks']['decoderRows']=True;report['metrics'].update(nativeCount=len(pts),span=pts[-1]-pts[0],firstGap=pts[1]-pts[0],maxGap=max(y-x for x,y in zip(pts,pts[1:])))
    except (ValueError,RuntimeError,OSError):report['checks']['decoderRows']=False
    try:need(pts is not None,'missing native PTS');g.raw_table.verify(p,pts,g.PIXELS,hevc=True);report['checks']['strictSamples']=True
    except (ValueError,RuntimeError,OSError):report['checks']['strictSamples']=False
    try:need(pts is not None,'missing native PTS');r=interval(rows,events,pts);report['checks']['strictSpan']=True;report['metrics'].update(r)
    except (ValueError,RuntimeError,OSError):report['checks']['strictSpan']=False
    need(g.d09.movie_digest(p)==report['original']['sha256'],'unchanged original after gates');report['transport']='pass' if all(report['checks'].values()) else 'fail';return report

def owned(command,cwd,timeout):
    p=sp.Popen(command,cwd=cwd,start_new_session=True)
    try:rc=p.wait(timeout=timeout)
    except BaseException:
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        p.wait(timeout=10);raise
    need(rc==0,'bounded diagnostic process failed')

def run_native(repo,work,xcodegen):
    repo=Path(repo).resolve();work=Path(work).absolute();out=stage(repo,work);old=os.getcwd();mask=os.umask(0o077);uid=None;errors=[];log=open(out/'run.log','xb');fds=[os.dup(1),os.dup(2)]
    try:
        os.dup2(log.fileno(),1);os.dup2(log.fileno(),2);os.chdir(work)
        tool=sp.check_output(['xcodebuild','-version'],timeout=20)+sp.check_output(['xcrun','--sdk','iphonesimulator','--show-sdk-version'],timeout=20);(out/'toolchain.txt').write_bytes(tool);need(tool.decode().splitlines()==['Xcode 27.3','Build version 27C47','27.3'],'exact native toolchain')
        h=helper(repo);bound=work/'bound';bound.mkdir(mode=0o700);h.compile_decoder(work,bound)
        toolgen=Path(xcodegen).resolve();need(toolgen.is_file() and '2.46.0' in sp.check_output([str(toolgen),'--version'],timeout=15,text=True),'exact installed generator');owned([str(toolgen),'generate'],work,60)
        owned(['xcodebuild','build-for-testing','-project','RecorderTransport.xcodeproj','-scheme','RecorderTransport','-configuration','Debug','-destination','generic/platform=iOS Simulator','-derivedDataPath','build','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-'],work,300)
        plans=list((work/'build/Build/Products').glob('*.xctestrun'));need(len(plans)==1 and plans[0].name=='RecorderTransport_iphonesimulator27.3-arm64.xctestrun','exact fresh diagnostic test plan');plan=plans[0];pins=build_pins(work,plan);(out/'build-pins.json').write_bytes(canonical(pins))
        sys.path.insert(0,str(work/'ci'));import record_phone_layout as ph
        inv=json.loads(ph.shell(*ph.SIM,'list','devicetypes','-j'))['devicetypes'];rts=json.loads(ph.shell(*ph.SIM,'list','runtimes','-j'))['runtimes'];kind=ph.select(inv,rts);need(kind=='com.apple.CoreSimulator.SimDeviceType.iPhone-17','exact native phone kind')
        uid=sp.check_output([*ph.SIM,'create','PhoneLayout',kind,ph.RUNTIME],timeout=90,text=True).strip();need(str(uuid.UUID(uid)).upper()==uid,'exact fresh UUID');os.environ['PHONE_UDID']=uid;ab=module(repo,AB);boot={'uid':uid}
        try:ab.boot_device(uid,boot,ph);need(BUNDLE not in ph.shell(*ph.SIM,'listapps',uid),'fresh synthetic app absent')
        finally:(out/'boot.json').write_bytes(canonical(boot))
        try:record(repo,work,plan,uid)
        except Exception as exc:errors.append('native:'+type(exc).__name__)
        need(build_pins(work,plan)==pins,'diagnostic built artifacts changed')
        for n,verb in (('summary.json','summary'),('native-tests.json','tests')):
            try:(out/n).write_bytes(sp.check_output(['xcrun','xcresulttool','get','test-results',verb,'--path',str(out/'Phone.xcresult')],timeout=60))
            except Exception as exc:errors.append('xcresult:'+type(exc).__name__)
        try:collect_motion(repo,work,out,uid)
        except Exception as exc:errors.append('motion-journal:'+type(exc).__name__)
        # Stop/cleanup native device before native decode, no concurrent capture.
        clean={'uid':uid};ab.cleanup_device(uid,clean);(out/'cleanup.json').write_bytes(canonical(clean));uid=None
        if (out/(STEM+'.mp4')).is_file():
            try:h.decode_originals(work,bound)
            except Exception as exc:errors.append('decoder:'+type(exc).__name__)
        else:errors.append('missing-original')
    except Exception as exc:errors.append('lifecycle:'+type(exc).__name__)
    finally:
        if uid is not None:
            try:
                ab=module(repo,AB);clean={'uid':uid};ab.cleanup_device(uid,clean);(out/'cleanup.json').write_bytes(canonical(clean))
            except Exception:errors.append('cleanup-incomplete')
        sys.stdout.flush();sys.stderr.flush();os.dup2(fds[0],1);os.dup2(fds[1],2);[os.close(x) for x in fds];log.close();os.chdir(old);os.umask(mask)
    try:report=analyze(repo,out)
    except Exception as exc:pins=obj('build-pins.json',4096);need(set(pins)=={'app','plugin','runner','plan'} and all(type(v) is str and re.fullmatch(r'[a-f0-9]{64}',v) for v in pins.values()),'diagnostic binary pins');report=dict(version=VERSION,kind=KIND,scope=SCOPE,productAcceptance='not-evaluated',visualReview='not-evaluated',transport='fail',error=type(exc).__name__)
    if errors:report.update(transport='fail',errors=errors)
    p=out/'diagnostic.json';p.write_bytes(canonical(report));p.chmod(0o600);return out,report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('source','stage','run-private'));p.add_argument('--repo',required=True,type=Path);p.add_argument('--work',type=Path);p.add_argument('--xcodegen',type=Path);a=p.parse_args();repo=a.repo.resolve()
    if a.mode=='source':source(repo);print('RECORDER_TRANSPORT_SOURCE_ONLY')
    elif a.mode=='stage':stage(repo,a.work);print('RECORDER_TRANSPORT_STAGED_ONLY')
    else:need(a.work is not None and a.xcodegen is not None,'explicit private native paths');_,r=run_native(repo,a.work,a.xcodegen);print('RECORDER_TRANSPORT_DIAGNOSTIC',r['transport'])
