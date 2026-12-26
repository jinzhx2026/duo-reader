"""D10 structural native receipt v2 candidate. No auto-run, no visual acceptance."""
import hashlib,io,json,math,os,re,stat,subprocess as sp,sys,tarfile,tempfile,types
from pathlib import Path
KIND='archive-live-structural';VERSION='D10-ARCHIVE-7';CASE='DuoReaderUITests/ArchiveLiveRestoreTests/testArchiveRecoverRealTXT'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
PINS={'ci/archive-live-callback-v7-draft/lifecycle.py':'04fac2c9d8397d891d6e21d94c1c526f1f04d673d2b3a37a8997715220588231','ci/archive-live-callback-v7-draft/callback_stream.py':'e7aa9861ea7ce59630dfc7dcff75fbc27de58b89ad7042ee8f395a1b1355919e','ci/archive-live-receipt-draft/state_pack.py':'b9789b16d2bc8fab97998eb0bca51bb293798983b77e94cbbe956972022dea62','ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699','ci/archive-live-host-draft/original.py':'3671d6125f601c0ec24692c52eb394c399d7bfe3d9f860626ef273fca291cec6'}
ALLOW={'archive-state.json':56<<20,'01-archive.mp4':1<<30,'pts.txt':64<<20,'decoder.json':4096,'lifecycle.json':64<<10,'cleanup.json':4096,'native-summary.json':2<<20,'native-tests.json':2<<20,'source-manifest.json':2<<20,'generated-before.json':2<<20,'generated-after.json':2<<20,'binary-pins.json':64<<10,'phone.json':4096,'displays.txt':64<<10,'record.log':4<<20,'xctest.log':32<<20,'structural.json':64<<10,'callback-stream.json':512<<10}

FAIL_ONLY={'build.log':32<<20,'archive-partial-state.json':56<<20,'native-failure.json':64<<10,'callback-stream.ndjson':256<<10,'callback-stream.stderr':16<<10}
ALL_INPUTS={**ALLOW,**FAIL_ONLY}
def allow_for(outcome):return ALLOW if outcome=='native-pass' else ALL_INPUTS

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(rows):
    d={}
    for k,v in rows:need(k not in d,'duplicate json');d[k]=v
    return d
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def number(v):need(type(v) in (int,float) and math.isfinite(v),'invalid epoch');return v
def source(repo,name):
    p=repo/name;need(p.resolve()==p and p.is_file(),'unsafe support source');b=p.read_bytes();need(sha(b)==PINS[name],'reviewed support drift');return b
def module(repo,name):
    p=repo/name;m=types.ModuleType('d10_structural_'+p.stem);m.__file__=str(p)
    exec(compile(source(repo,name),str(p),'exec'),m.__dict__);return m
def modules(repo):
    h=module(repo,'ci/archive-live-host-draft/host.py');l=module(repo,'ci/archive-live-callback-v7-draft/lifecycle.py');s=module(repo,'ci/archive-live-receipt-draft/state_pack.py')
    # original imports host; bind only pinned host in temporary import slot.
    old=sys.modules.get('host');sys.modules['host']=h
    try:o=module(repo,'ci/archive-live-host-draft/original.py')
    finally:
        if old is None:sys.modules.pop('host',None)
        else:sys.modules['host']=old
    return h,l,s,o

# Failure-only bounded actual exception diagnostics. Never called on success.
FAILURE_FILE='native-failure.json'
FAILURE_FORMAT='D10-FAILURE-DIAGNOSTIC-1'
FAILURE_PHASES=('native-lifecycle-exception','native-structural-gate-exception')
OBSERVED_EVENTS=('created','record-request','record-ready','test-start','test-exit','record-stop','state-replay')

def limited_text(value,limit):
    # Preserve an actual bounded UTF-8 prefix, explicitly mark truncation.
    raw=str(value).encode('utf-8','backslashreplace')
    text=raw[:limit].decode('utf-8','ignore')
    n=len(text.encode('utf-8'))
    return dict(text=text,bytes=len(raw),storedBytes=n,truncated=n<len(raw))

def failure_path(filename,repo,out):
    p=Path(filename)
    if p.is_absolute():
        for label,root in (('repo',repo),('scratch',out.parent)):
            if p.is_relative_to(root):return limited_text(label+':'+str(p.relative_to(root)),128)
    return limited_text('external:'+p.name,128)

def observed_json(out,name,limit):
    # Identity of actual existing private bytes, not a fabricated state.
    p=out/name
    try:
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError:return dict(availability='absent'),None
    except OSError:return dict(availability='unreadable'),None
    try:
        with os.fdopen(fd,'rb') as f:
            a=os.fstat(f.fileno())
            need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_mode&0o077==0 and 0<a.st_size<=limit,'unsafe failure evidence')
            raw=f.read(limit+1);b=os.fstat(f.fileno())
        need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),'changed failure evidence')
        desc=dict(availability='read',size=len(raw),sha256=sha(raw))
        try:
            obj=json.loads(raw,object_pairs_hook=unique)
            need(type(obj) is dict,'not failure evidence object')
        except (ValueError,TypeError):return dict(desc,availability='unparsed'),None
        return desc,obj
    except (ValueError,OSError):return dict(availability='unreadable'),None

def exception_diagnostic(repo,out,phase,exc):
    """In-memory actual exception/observed phase metadata; no print or I/O write."""
    from collections import deque
    need(phase in FAILURE_PHASES and isinstance(exc,Exception),'actual bounded failure required')
    lifecycle,life=observed_json(out,'lifecycle.json',64<<10)
    if life is not None:
        events=life.get('events')
        if type(events) is list and all(type(e) is dict for e in events):
            labels=[e.get('event') for e in events]
            if labels==list(OBSERVED_EVENTS[:len(labels)]) and type(life.get('diagnosticCompleted')) is bool:
                lifecycle.update(eventCount=len(labels),lastEvent=labels[-1] if labels else None,
                                 diagnosticCompleted=life['diagnosticCompleted'])
    cleanup,clean=observed_json(out,'cleanup.json',4096)
    if clean is not None:
        if type(clean.get('cleanupConfirmed')) is bool:cleanup['cleanupConfirmed']=clean['cleanupConfirmed']
        if type(clean.get('created')) is bool:cleanup['created']=clean['created']
        if type(clean.get('error')) is str:cleanup['reportedErrorType']=limited_text(clean['error'],128)
    chain=[];seen=set();relation='caught';current=exc
    while current is not None and len(chain)<4 and id(current) not in seen:
        seen.add(id(current));frames=deque(maxlen=8);count=0;tb=current.__traceback__
        while tb is not None:
            code=tb.tb_frame.f_code;count+=1
            frames.append(dict(file=failure_path(code.co_filename,repo,out),
                               function=limited_text(code.co_name,64),line=tb.tb_lineno))
            tb=tb.tb_next
        row=dict(relation=relation,errorType=limited_text(type(current).__module__+'.'+type(current).__qualname__,128),
                 message=limited_text(current,512),frames=list(frames),frameCount=count)
        if isinstance(current,OSError) and type(current.errno) is int:row['errno']=current.errno
        if isinstance(current,sp.CalledProcessError) and type(current.returncode) is int:row['exitCode']=current.returncode
        if isinstance(current,sp.TimeoutExpired) and type(current.timeout) in (int,float) and math.isfinite(current.timeout):row['timeoutSeconds']=current.timeout
        chain.append(row)
        if current.__cause__ is not None:current=current.__cause__;relation='cause'
        elif current.__context__ is not None:
            relation='suppressed-context' if current.__suppress_context__ else 'context'
            current=current.__context__
        else:current=None
    result=dict(version=FAILURE_FORMAT,scope='actual-exception-diagnostic-only',phase=phase,
                lifecycle=lifecycle,cleanup=cleanup,exceptions=chain,chainTruncated=current is not None)
    raw=canonical(result);need(len(raw)<=FAIL_ONLY[FAILURE_FILE],'bounded failure diagnostic')
    validate_failure_diagnostic(raw);return raw

def validate_failure_diagnostic(raw):
    need(type(raw) is bytes and 0<len(raw)<=FAIL_ONLY[FAILURE_FILE],'failure diagnostic size')
    d=json.loads(raw,object_pairs_hook=unique)
    need(canonical(d)==raw and type(d) is dict and set(d)=={'version','scope','phase','lifecycle','cleanup','exceptions','chainTruncated'} and
         d['version']==FAILURE_FORMAT and d['scope']=='actual-exception-diagnostic-only' and d['phase'] in FAILURE_PHASES and type(d['chainTruncated']) is bool,'failure diagnostic schema')
    def check_text(v,limit):
        need(type(v) is dict and set(v)=={'text','bytes','storedBytes','truncated'} and type(v['text']) is str and
             type(v['bytes']) is int and type(v['storedBytes']) is int and type(v['truncated']) is bool and
             0<=v['storedBytes']==len(v['text'].encode('utf-8'))<=min(v['bytes'],limit) and v['truncated']==(v['storedBytes']<v['bytes']),'failure text bound')
    def check_observed(v,kind):
        need(type(v) is dict and v.get('availability') in ('absent','unreadable','read','unparsed'),'failure observation schema')
        if v['availability'] in ('absent','unreadable'):
            need(set(v)=={'availability'},'unavailable observation data');return
        allowed={'availability','size','sha256'}
        need(type(v.get('size')) is int and 0<v['size']<=(64<<10 if kind=='lifecycle' else 4096) and type(v.get('sha256')) is str and re.fullmatch(r'[0-9a-f]{64}',v['sha256']),'failure observation identity')
        if v['availability']=='unparsed':need(set(v)==allowed,'unparsed observation data');return
        if kind=='lifecycle' and 'eventCount' in v:
            allowed|={'eventCount','lastEvent','diagnosticCompleted'}
            n=v['eventCount'];need(type(n) is int and 0<=n<=len(OBSERVED_EVENTS) and v.get('lastEvent')==(OBSERVED_EVENTS[n-1] if n else None) and type(v.get('diagnosticCompleted')) is bool,'observed lifecycle prefix')
        if kind=='cleanup':
            for k in ('cleanupConfirmed','created'):
                if k in v:need(type(v[k]) is bool,'cleanup flag');allowed.add(k)
            if 'reportedErrorType' in v:check_text(v['reportedErrorType'],128);allowed.add('reportedErrorType')
        need(set(v)==allowed,'unexpected observed metadata')
    check_observed(d['lifecycle'],'lifecycle');check_observed(d['cleanup'],'cleanup')
    rows=d['exceptions'];need(type(rows) is list and 1<=len(rows)<=4,'exception chain bound')
    for i,row in enumerate(rows):
        fixed={'relation','errorType','message','frames','frameCount'}
        need(type(row) is dict and fixed<=set(row)<=fixed|{'errno','exitCode','timeoutSeconds'} and
             row['relation'] in (('caught',) if not i else ('cause','context','suppressed-context')),'exception row schema')
        check_text(row['errorType'],128);check_text(row['message'],512)
        frames=row['frames'];count=row['frameCount']
        need(type(frames) is list and type(count) is int and 0<=len(frames)==min(count,8),'trace frame bound')
        for frame in frames:
            need(type(frame) is dict and set(frame)=={'file','function','line'} and type(frame['line']) is int and frame['line']>=0,'trace frame schema')
            check_text(frame['file'],128);check_text(frame['function'],64)
        for k in ('errno','exitCode'):
            if k in row:need(type(row[k]) is int,'exception status type')
        if 'timeoutSeconds' in row:need(type(row['timeoutSeconds']) in (int,float) and math.isfinite(row['timeoutSeconds']),'exception timeout type')
    return d

def bind_failure_diagnostic(d,reason,files):
    expected={'native-lifecycle-exception':'native-lifecycle-incomplete','native-structural-gate-exception':'native-structural-gate-failed'}
    need(expected[d['phase']]==reason,'failure diagnostic phase/reason mismatch')
    for field,name in (('lifecycle','lifecycle.json'),('cleanup','cleanup.json')):
        obs=d[field];descriptor=files.get(name)
        if obs['availability'] in ('read','unparsed'):
            need(descriptor=={'bytes':obs['size'],'sha256':obs['sha256']},'failure observation bytes mismatch')
        else:
            # Unreadable is not an absence assertion, but cannot authenticate
            # a subsequently packed file either. Omit rather than overclaim.
            need(descriptor is None,'unbound failure observation')

def record_exception(repo,out,phase,exc):
    """Atomic private failure-only record; caller may retain a fail receipt if unavailable."""
    repo,out=Path(repo).resolve(),Path(out)
    need(out.is_absolute() and out.resolve()==out and out.is_dir() and out.stat().st_mode&0o077==0 and not out.is_relative_to(repo),'private diagnostic output')
    raw=exception_diagnostic(repo,out,phase,exc)
    dest=out/FAILURE_FILE;need(not dest.exists() and not dest.is_symlink(),'failure diagnostic already exists')
    fd,tmp=tempfile.mkstemp(prefix='.failure-',dir=out)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        need(Path(tmp).read_bytes()==raw,'failure diagnostic changed')
        os.link(tmp,dest,follow_symlinks=False)
    finally:os.unlink(tmp)

GENERATED_PATH='ci/archive-live-generated-v5-draft/generated.py'
GENERATED_SHA='4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802'
GENERATED_STAGES=('generated-before.json','generated-after.json')
def generated_module():
    p=Path(__file__).resolve().parent.parent/'archive-live-generated-v5-draft'/'generated.py';raw=p.read_bytes()
    need(p.resolve()==p and p.is_file() and sha(raw)==GENERATED_SHA,'generated audit helper drift')
    m=types.ModuleType('d10_v5_generated');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def generated_prefix(files,raws,*,lifecycle_raw=None,audit=None):
    if not raws:return {}
    need(set(raws)<=set(GENERATED_STAGES) and ('generated-after.json' not in raws or 'generated-before.json' in raws),'generated audit prefix')
    source=files.get('source-manifest.json')
    need(type(source) is dict and type(source.get('sha256')) is str and re.fullmatch(r'[0-9a-f]{64}',source['sha256']),'missing source manifest binding for generated audit')
    need(type(lifecycle_raw) is bytes and files.get('lifecycle.json')=={'bytes':len(lifecycle_raw),'sha256':sha(lifecycle_raw)},'generated audit missing actual lifecycle bytes')
    life=json.loads(lifecycle_raw,object_pairs_hook=unique)
    need(type(life) is dict and type(life.get('events')) is list and life['events'] and type(life['events'][0]) is dict,'generated audit precedes actual created event')
    events=life['events']
    need(all(type(e) is dict and type(e.get('epoch')) in (int,float) and math.isfinite(e['epoch']) for e in events) and
         [e.get('event') for e in events]==list(OBSERVED_EVENTS[:len(events)]) and
         all(a['epoch']<b['epoch'] for a,b in zip(events,events[1:])),'generated actual lifecycle event chronology')
    g=generated_module();created=g.created_event(events[0]);prior=None;result={}
    need(life.get('udid')==created['udid'] and life.get('name')==created['name'],'generated lifecycle device mismatch')
    cutoffs=[e['epoch'] for e in events[1:] if e.get('event')=='record-request']
    need(len(cutoffs)<=1 and all(type(t) in (int,float) and math.isfinite(t) for t in cutoffs),'generated lifecycle cutoff mismatch')
    for name in GENERATED_STAGES:
        if name not in raws:break
        prior=g.validate(raws[name],name,source['sha256'],prior,audit)
        need(prior['created']==created and (not cutoffs or prior['stageEpoch']<=cutoffs[0]),'generated audit lifecycle phase mismatch')
        result[name]={'plists':{p:v['sha256'] for p,v in prior['plists'].items()},'pbxSHA256':prior['pbx']['sha256'],'stageEpoch':prior['stageEpoch']}
    return dict(sourceManifestSHA256=source['sha256'],created=created,stages=result)

def actual_tests(raw,summary,phone):
    # Apple xcresulttool modern tree; unrecognized schema fails closed.
    obj=json.loads(raw,object_pairs_hook=unique);need(type(obj) is dict and type(obj.get('testNodes')) is list,'native test tree schema')
    leaf=[]
    def walk(n,ancestors,depth):
        need(type(n) is dict and depth<12 and type(n.get('nodeType')) is str,'native test node schema')
        k=n['nodeType'];children=n.get('children',[]);need(type(children) is list,'native test children')
        if k=='Test Case':
            need(not children,'unexpected test case children');leaf.append((n,ancestors));return
        need(k in ('Test Plan','Unit test bundle','UI test bundle','Test Suite','Test Target','Test Bundle') and children,'unexpected native tree node')
        for c in children:walk(c,ancestors+[n],depth+1)
    for n in obj['testNodes']:walk(n,[],0)
    need(len(leaf)==1,'not exactly one actual case');n,parents=leaf[0]
    ident=n.get('nodeIdentifier');need(type(ident) is str and ident.removesuffix('()')==CASE.split('/',1)[1] and n.get('result')=='Passed','wrong actual case or result')
    bundles=[p for p in parents if p.get('nodeType') in ('Unit test bundle','UI test bundle','Test Target','Test Bundle')]
    need(len(bundles)==1 and bundles[0].get('nodeType')=='UI test bundle','wrong actual test bundle type/count')
    bundle=bundles[0]
    labels=[bundle[k] for k in ('name','nodeIdentifier') if k in bundle]
    need(labels and all(v=='DuoReaderUITests' for v in labels),'wrong actual UI test target')
    # Device binding comes independently from exact sole summary configuration.
    c=summary.get('devicesAndConfigurations');need(type(c) is list and len(c)==1,'ambiguous XCTest device')
    row=c[0];d=row['device'];expected=dict(deviceId=phone['udid'],deviceName=phone['name'],modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator')
    need(all(d.get(k)==v for k,v in expected.items()),'actual XCTest device mismatch')
    counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
    need(summary.get('result')=='Passed' and type(summary.get('totalTestCount')) is int and summary['totalTestCount']==1 and all(type(x.get(k)) is int and x[k]==v for x in (row,summary) for k,v in counts.items()),'actual XCTest outcome mismatch')
    if 'testFailures' in summary:need(summary['testFailures']==[],'contradictory actual XCTest failures')
    # Reject contradictory independent fields when present; absence is not a
    # second device proof. Unknown present shapes fail closed.
    if 'devices' in obj:
        devices=obj['devices']
        need(type(devices) is list and len(devices)==1 and type(devices[0]) is dict,'ambiguous actual tree device')
        device=devices[0]
        need(device.get('deviceId')==expected['deviceId'],'wrong actual tree device')
        need(all(device[k]==v for k,v in expected.items() if k in device),'contradictory actual tree device')
    if 'testPlanConfigurations' in obj:
        configs=obj['testPlanConfigurations'];config=row.get('testPlanConfiguration')
        need(type(configs) is list and len(configs)==1 and type(configs[0]) is dict and type(config) is dict,'ambiguous actual tree configuration')
        actual=configs[0];identifier=config.get('configurationId')
        need(type(identifier) is str and bool(identifier) and actual.get('configurationId')==identifier,'wrong actual tree configuration')
        need(all(actual[k]==v for k,v in config.items() if k in actual),'contradictory actual tree configuration')
    return n.get('nodeIdentifier')

def evaluate(repo,out,commit,*,capture=False):
    repo=Path(repo).resolve();out=Path(out).resolve();h,l,s,o=modules(repo);h.private_dir(out)
    need(re.fullmatch(r'[0-9a-f]{40}',commit) and l.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact source commit required')
    def raw(n):return h.read(out,out/n,ALLOW[n])
    def obj(n):return json.loads(raw(n),object_pairs_hook=unique)
    manifest=obj('source-manifest.json')
    source_raw=raw('source-manifest.json')
    life_raw=raw('lifecycle.json')
    generated=generated_prefix({'source-manifest.json':{'bytes':len(source_raw),'sha256':sha(source_raw)},
                               'lifecycle.json':{'bytes':len(life_raw),'sha256':sha(life_raw)}},
                               {name:raw(name) for name in GENERATED_STAGES},lifecycle_raw=life_raw,
                               audit=generated_module().load_audit(repo))
    need(set(generated['stages'])==set(GENERATED_STAGES),'missing completed generated audit')
    with tempfile.TemporaryDirectory(prefix='d10-source-replay-') as d:
        need(l.prepare(repo,Path(d).resolve()/'build')==manifest,'source manifest mismatch')
    phone=obj('phone.json');u=h.uid(phone['udid']);name=phone['name'];h.uid(name.removeprefix('DuoArchive-'))
    need(set(phone)=={'udid','name','case','model','ios','display','pixels'} and name.startswith('DuoArchive-') and phone['case']==CASE and phone['model']=='iPhone18,3' and phone['ios']=='27.3' and phone['pixels']==[1206,2622] and l.panel(raw('displays.txt').decode())==phone['display'],'actual phone identity')
    clean=obj('cleanup.json');need(clean==dict(cleanupConfirmed=True,created=True,udid=u,name=name),'exact cleanup unconfirmed')
    pins=obj('binary-pins.json');need(set(pins)=={'apps','pluginSHA256','planSHA256'} and set(pins['apps'])=={h.BUNDLE,h.RUNNER,h.DONOR} and all(h.digest(x) for x in (*pins['apps'].values(),pins['pluginSHA256'],pins['planSHA256'])),'binary pins')
    state=obj('lifecycle.json');need(set(state)=={'case','events','diagnosticCompleted','acceptance','name','udid'} and state['case']==CASE and state['name']==name and state['udid']==u and state['diagnosticCompleted'] is True and state['acceptance']=='not-evaluated','lifecycle incomplete')
    ev=state['events'];need([e.get('event') for e in ev]==['created','record-request','record-ready','test-start','test-exit','record-stop','state-replay'],'actual lifecycle order')
    ts=[number(e['epoch']) for e in ev];need(all(a<b for a,b in zip(ts,ts[1:])),'actual lifecycle chronology')
    need(ev[0]['udid']==u and ev[0]['name']==name and ev[1]['display']==phone['display'] and ev[1]['codec']=='hevc' and ev[3]['case']==CASE and ev[4]['status']==0 and ev[6]['scope']=='read-only-state-only' and ev[6]['checkpoints']==5,'event identity')
    need(all(type(ev[i]['pid']) is int and ev[i]['pid']>0 for i in (1,3)) and ev[1]['pid']!=ev[3]['pid'],'process identity')
    need(raw('record.log').count(b'Recording started')==1,'actual recorder readiness')
    summary=obj('native-summary.json')
    if capture:
        bundle=out/'Phone.xcresult';h.exact_path(bundle,out);need(bundle.is_dir(),'missing actual native result')
        need(not (out/'native-tests.json').exists(),'stale actual test tree')
        b=sp.check_output(['xcrun','xcresulttool','get','test-results','tests','--path',str(bundle)],timeout=60,stderr=sp.DEVNULL);h.store(out,out/'native-tests.json',b,ALLOW['native-tests.json'])
    case_id=actual_tests(raw('native-tests.json'),summary,phone)
    # Exact actual invocation and test start/pass, independent of result tree.
    log=raw('xctest.log').decode();import shlex
    commands=[]
    for line in log.splitlines():
        line=line.strip()
        if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',line):
            a=shlex.split(line)
            if Path(a[0]).name=='xcodebuild' and a[1:2]==['test-without-building']:commands.append(a)
    need(len(commands)==1,'actual invocation absent');a=commands[0]
    need([x for x in a if x.startswith('-only-testing:')]==['-only-testing:'+CASE],'actual invocation case')
    for k,v in (('-destination','platform=iOS Simulator,id='+u),('-parallel-testing-enabled','NO')):need(a.count(k)==1 and a[a.index(k)+1]==v,'actual invocation device')
    for k,v in (('-xctestrun','DuoReader_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):need(a.count(k)==1 and Path(a[a.index(k)+1]).name==v,'actual invocation path')
    cases=re.findall(r"(?m)^\s*Test Case '([^']+)' (started|passed|failed|skipped)[^\n]*$",log)
    expected='-[DuoReaderUITests.ArchiveLiveRestoreTests testArchiveRecoverRealTXT]';need(cases==[(expected,'started'),(expected,'passed')],'actual exact test lifecycle')
    identity=dict(udid=u,name=name,binaries=pins['apps'],plugin_sha=pins['pluginSHA256'])
    if capture:
        packed=s.packed(repo,out,**identity);h.store(out,out/'archive-state.json',packed,ALLOW['archive-state.json'])
        o.decode_original(repo,out)
    packed=raw('archive-state.json');replay=s.unpacked(repo,packed,**identity);times=replay['checkpointEpochs']
    live=module(repo,'ci/archive-live-callback-v7-draft/callback_stream.py').verify_report(raw('callback-stream.json'),state,phone,pins,packed)
    need(json.loads(canonical(times))==ev[6]['checkpointEpochs'] and replay['checkpoints']==5,'actual replay/lifecycle mismatch')
    start=number(summary['startTime']);finish=number(summary['finishTime']);need(ts[2]<=ts[3] and ts[3]-2<=start<finish<=ts[4]+2<ts[5]+2,'actual test window')
    for t,captured,observed in times.values():need(start-2<=t<=captured<=observed<=finish+2,'actual checkpoint test window')
    sample=o.verify_samples(repo,out,recorded_identity=ev[5]['original'])
    pts=o.rows(raw('pts.txt'));need(pts[-1]-pts[0]>=finish-start-2 and pts[-1]-pts[0]<=ts[5]-ts[1]+5,'original duration/test window mismatch')
    return dict(version=VERSION,case=CASE,commit=commit,udid=u,name=name,nativeTest=case_id,checkpoints=5,original=ev[5]['original'],samples=sample['samples'],cleanupConfirmed=True,generatedPlists=generated,callbackStream=live,visualReview='pending',scope='structural-native-only')

def partial_state(h,out):
    """Failure-only raw prefix, never state_pack.packed or semantic replay."""
    import base64
    root=out/'archive-state';h.private_dir(root)
    names={p.name for p in root.iterdir()};expected=[h.name_at(i,s) for i,s in enumerate(h.STAGES)]
    need('session.json' in names and names-{'session.json'}==set(expected[:len(names)-1]),'invalid partial state folders')
    paths={'session.json':root/'session.json'}
    fixed={'state.json','ack.json','ack.bin','request.bin','catalog.bin','prefs.bin','donor.bin'}
    for folder in expected[:len(names)-1]:
        p=root/folder;h.private_dir(p);entries={x.name:x for x in p.iterdir()}
        originals=set(entries)-fixed
        need(len(originals)<=1 and all(re.fullmatch(r'[0-9a-f]{64}\.txt',n) for n in originals),'unsafe partial state inventory')
        for n,path in entries.items():paths[folder+'/'+n]=path
    total=0;rows={}
    for name,path in sorted(paths.items()):
        h.exact_path(path,root);need(path.stat().st_mode&0o077==0,'nonprivate partial state')
        limit,empty=h.limits(path.name);raw=h.read(root,path,limit,empty)
        total+=len(raw);need(total<=h.MAX_TOTAL,'partial state bound')
        rows[name]=dict(size=len(raw),sha256=h.sha(raw),base64=base64.b64encode(raw).decode('ascii'))
    need({p.name for p in root.iterdir()}==names,'partial inventory drift')
    for folder in expected[:len(names)-1]:
        need({x.name for x in (root/folder).iterdir()}=={n.split('/',1)[1] for n in paths if n.startswith(folder+'/')},'partial folder drift')
    for name,path in paths.items():
        limit,empty=h.limits(path.name)
        need(path.stat().st_mode&0o077==0 and h.info(h.read(root,path,limit,empty))=={'size':rows[name]['size'],'sha256':rows[name]['sha256']},'partial state changed')
    raw=h.canonical(dict(version='D10-ARCHIVE-PARTIAL-1',scope='raw-diagnostic-only',entries=rows))
    need(len(raw)<=FAIL_ONLY['archive-partial-state.json'],'partial pack bound');return raw

def capture_failure(repo,out):
    """Best effort actual failed bundle/prefix evidence only, no fake records."""
    h,_,_,_=modules(repo)
    def publish(name,raw,limit):
        # New private regular file, no partial publication if write fails.
        dest=out/name;h.exact_path(dest,out)
        fd,temporary=tempfile.mkstemp(prefix='.diagnostic-',dir=out)
        try:
            with os.fdopen(fd,'wb') as f:
                need(0<len(raw)<=limit,'diagnostic bound')
                f.write(raw);f.flush();os.fsync(f.fileno())
            need(h.read(out,Path(temporary),limit)==raw,'diagnostic changed')
            os.link(temporary,dest,follow_symlinks=False)
        finally:os.unlink(temporary)
    if (out/'archive-state').is_dir() and not (out/'archive-partial-state.json').exists():
        try:publish('archive-partial-state.json',partial_state(h,out),FAIL_ONLY['archive-partial-state.json'])
        except (ValueError,RuntimeError,OSError,KeyError,TypeError,IndexError):pass
    bundle=out/'Phone.xcresult'
    if bundle.is_dir():
        try:h.exact_path(bundle,out)
        except ValueError:return
        for command,name in (('summary','native-summary.json'),('tests','native-tests.json')):
            if (out/name).exists():continue
            try:
                raw=sp.check_output(['xcrun','xcresulttool','get','test-results',command,'--path',str(bundle)],timeout=60,stderr=sp.DEVNULL)
                need(0<len(raw)<=ALLOW[name] and type(json.loads(raw,object_pairs_hook=unique)) is dict,'invalid partial result')
                publish(name,raw,ALLOW[name])
            except (ValueError,RuntimeError,OSError,KeyError,TypeError,IndexError,sp.SubprocessError):pass

def bind_callback_report(report,files):
    detail=report.get('callbackStream');raw=files.get('callback-stream.json')
    need(type(detail) is dict and set(detail)=={'scope','callbacks','reportSHA256','collectorPID'} and detail['scope']=='actual-live-unified-log-only' and type(detail['callbacks']) is int and detail['callbacks']==2 and type(detail['collectorPID']) is int and detail['collectorPID']>0 and type(raw) is dict and detail['reportSHA256']==raw.get('sha256'),'positive callback stream report mismatch')

def pack_stream(out,stream,run,commit,*,report,reason=None):
    """Internal stream packer, no plain archive path. Sender calls evaluate first."""
    need(type(run) is str and re.fullmatch(r'[0-9]{1,20}',run) and re.fullmatch(r'[0-9a-f]{40}',commit),'receipt identity')
    outcome='native-pass' if report is not None else 'fail'
    if report is not None:
        need(not (Path(out)/FAILURE_FILE).exists() and not (Path(out)/FAILURE_FILE).is_symlink(),'actual exception diagnostic forbids pass')
        need(report.get('version')==VERSION and report.get('case')==CASE and report.get('commit')==commit and report.get('visualReview')=='pending' and report.get('scope')=='structural-native-only' and reason is None,'structural report scope')
    else:need(reason in ('native-lifecycle-incomplete','native-structural-gate-failed'),'failure reason')
    out=Path(out).resolve();need(out.is_dir() and out.stat().st_mode&0o077==0,'private evidence root')
    files={};missing=[];generated_raw={};lifecycle_raw=None;root=os.open(out,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        with tarfile.open(fileobj=stream,mode='w|') as tar:
            for name,limit in allow_for(outcome).items():
                if name=='structural.json':
                    if report is None:missing.append(name);continue
                    b=canonical(report);need(len(b)<=limit,'report bound');item=tarfile.TarInfo(name);item.size=len(b);item.mode=0o600;tar.addfile(item,io.BytesIO(b));files[name]={'bytes':len(b),'sha256':sha(b)};continue
                try:fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=root)
                except FileNotFoundError:
                    need(outcome=='fail','required evidence missing');missing.append(name);continue
                except OSError:
                    if name==FAILURE_FILE or (outcome=='fail' and name in GENERATED_STAGES):missing.append(name);continue
                    raise
                with os.fdopen(fd,'rb') as f:
                    if name in GENERATED_STAGES:
                        try:
                            a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and stat.S_IMODE(a.st_mode)==0o600 and 0<a.st_size<=limit,'unsafe generated audit record')
                            b=f.read(limit+1);z=os.fstat(fd)
                            need(len(b)==a.st_size==z.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mtime_ns,z.st_ctime_ns),'generated audit changed')
                            candidate=dict(generated_raw,**{name:b});generated_prefix(files,candidate,lifecycle_raw=lifecycle_raw)
                        except (ValueError,RuntimeError,OSError,KeyError,TypeError,IndexError):
                            need(outcome=='fail','invalid required generated audit');missing.append(name);continue
                        item=tarfile.TarInfo(name);item.size=len(b);item.mode=0o600;tar.addfile(item,io.BytesIO(b));files[name]={'bytes':len(b),'sha256':sha(b)}
                        generated_raw=candidate;continue
                    if name==FAILURE_FILE:
                        # This optional diagnostic must be valid and bind the
                        # exact already-packed lifecycle/cleanup bytes. A
                        # stale/malformed record is missing, not poison for
                        # the actual other failure evidence.
                        try:
                            a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and stat.S_IMODE(a.st_mode)==0o600 and 0<a.st_size<=limit,'unsafe optional failure diagnostic')
                            b=f.read(limit+1);z=os.fstat(fd)
                            need(len(b)==a.st_size==z.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mtime_ns,z.st_ctime_ns),'failure diagnostic changed')
                            d=validate_failure_diagnostic(b);bind_failure_diagnostic(d,reason,files)
                        except (ValueError,RuntimeError,OSError,KeyError,TypeError,IndexError):
                            missing.append(name);continue
                        item=tarfile.TarInfo(name);item.size=len(b);item.mode=0o600;tar.addfile(item,io.BytesIO(b));files[name]={'bytes':len(b),'sha256':sha(b)}
                        continue
                    a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size>=0,'unsafe evidence input')
                    if name in FAIL_ONLY and a.st_size>limit:missing.append(name);continue
                    need(a.st_size<=limit,'unsafe evidence input')
                    if not a.st_size:
                        need(outcome=='fail','required evidence empty');missing.append(name);continue
                    class HashReader:
                        def __init__(self):self.d=hashlib.sha256();self.n=0;self.lifecycle=bytearray()
                        def read(self,n):
                            b=f.read(n);self.d.update(b);self.n+=len(b)
                            if name=='lifecycle.json':self.lifecycle.extend(b)
                            return b
                    reader=HashReader();item=tarfile.TarInfo(name);item.mode=0o600;item.size=a.st_size;tar.addfile(item,reader);z=os.fstat(fd)
                    need(reader.n==a.st_size==z.st_size and (a.st_ino,a.st_dev,a.st_ctime_ns,a.st_mtime_ns)==(z.st_ino,z.st_dev,z.st_ctime_ns,z.st_mtime_ns),'evidence changed during stream')
                    files[name]={'bytes':reader.n,'sha256':reader.d.hexdigest()}
                    if name=='lifecycle.json':lifecycle_raw=bytes(reader.lifecycle)
            need(files and (outcome=='fail' or not missing),'incomplete evidence pack')
            if report is not None:
                need(report.get('generatedPlists')==generated_prefix(files,generated_raw,lifecycle_raw=lifecycle_raw) and set(generated_raw)==set(GENERATED_STAGES),'positive generated report mismatch')
                bind_callback_report(report,files)
            m=dict(version=VERSION,kind=KIND,case=CASE,run=run,commit=commit,result=outcome,visualReview='pending' if report else 'not-evaluated',reason=reason,files=files,missing=sorted(missing))
            b=canonical(m);item=tarfile.TarInfo('manifest.json');item.mode=0o600;item.size=len(b);tar.addfile(item,io.BytesIO(b))
    finally:os.close(root)
    return m

def seal(repo,out,cipher,run,commit,*,age='age',native_failed=False):
    """Future explicit sender only; no age invocation in offline tests.
    Return ciphertext-only technical outcome. No optical acceptance or upload.
    """
    repo,out,cipher=map(lambda p:Path(p).resolve(),(repo,out,cipher));need(not cipher.exists() and not cipher.is_relative_to(repo) and not cipher.is_relative_to(out),'fresh disjoint ciphertext')
    need(cipher.parent.is_dir() and cipher.parent.stat().st_mode&0o077==0,'private ciphertext directory')
    report=None;reason='native-lifecycle-incomplete' if native_failed else None
    if not native_failed:
        try:
            need(not (out/FAILURE_FILE).exists() and not (out/FAILURE_FILE).is_symlink(),'actual exception diagnostic forbids pass')
            report=evaluate(repo,out,commit,capture=True)
        except (ValueError,RuntimeError,OSError,KeyError,TypeError,IndexError,sp.SubprocessError) as exc:
            reason='native-structural-gate-failed'
            try:record_exception(repo,out,'native-structural-gate-exception',exc)
            except Exception:pass
    if report is None:capture_failure(repo,out)
    fd=os.open(cipher,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,'wb') as dest:
            p=sp.Popen([age,'-r',RECIPIENT],stdin=sp.PIPE,stdout=dest,stderr=sp.DEVNULL)
            try:
                m=pack_stream(out,p.stdin,run,commit,report=report,reason=reason)
                p.stdin.close();need(p.wait(timeout=180)==0,'age sender failed');dest.flush();os.fsync(dest.fileno())
            finally:
                if p.poll() is None:p.kill();p.wait(timeout=15)
        # Re-evaluate after streaming to refuse changed accepted facts. Also
        # independently hash every current packed input vs emitted manifest.
        if report is not None:
            need(evaluate(repo,out,commit,capture=False)==report,'structural evidence changed')
            need(not (out/FAILURE_FILE).exists() and not (out/FAILURE_FILE).is_symlink(),'actual exception appeared after positive replay')
        for name,descriptor in m['files'].items():
            if name=='structural.json':continue
            path=out/name;fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            with os.fdopen(fd,'rb') as f:
                a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size==descriptor['bytes'],'packed file changed');d=hashlib.sha256()
                for b in iter(lambda:f.read(1<<20),b''):d.update(b)
                z=os.fstat(fd);need((a.st_ino,a.st_ctime_ns,a.st_mtime_ns)==(z.st_ino,z.st_ctime_ns,z.st_mtime_ns) and d.hexdigest()==descriptor['sha256'],'packed file changed')
        with cipher.open('rb') as f:need(f.read(31)==b'age-encryption.org/v1\n-> X25519','invalid age ciphertext')
        if report is not None:need(not (out/FAILURE_FILE).exists() and not (out/FAILURE_FILE).is_symlink(),'actual exception appeared before positive publication')
        return m['result']
    except BaseException:
        cipher.unlink(missing_ok=True);raise

def check_tar(stream,run,commit,*,manifest=False):
    """Structural receipt manifest integrity, no extraction or semantic acceptance.
    Private receiver must re-run evaluate on bounded, privately restored evidence.
    """
    files={};seen=set();m=None;report=None;failure_detail=None;generated_raw={};lifecycle_raw=None
    with tarfile.open(fileobj=stream,mode='r|') as t:
        for e in t:
            n=e.name;need(n not in seen and (n in ALL_INPUTS or n=='manifest.json') and e.type==tarfile.REGTYPE and not e.linkname,'unsafe receipt member');seen.add(n)
            limit=64<<10 if n=='manifest.json' else ALL_INPUTS[n];need(0<e.size<=limit,'receipt member bound');f=t.extractfile(e);need(f is not None,'receipt member missing')
            if n in GENERATED_STAGES:
                b=f.read(limit+1);need(len(b)==e.size,'truncated generated audit');generated_raw[n]=b
                files[n]={'bytes':len(b),'sha256':sha(b)};continue
            if n==FAILURE_FILE:
                b=f.read(limit+1);need(len(b)==e.size,'truncated failure diagnostic');failure_detail=validate_failure_diagnostic(b)
                files[n]={'bytes':len(b),'sha256':sha(b)};continue
            if n in ('manifest.json','structural.json'):
                b=f.read(limit+1);need(len(b)==e.size,'truncated receipt');v=json.loads(b,object_pairs_hook=unique);need(canonical(v)==b,'noncanonical receipt')
                if n=='manifest.json':m=v;continue
                report=v;files[n]={'bytes':len(b),'sha256':sha(b)};continue
            d=hashlib.sha256();count=0;life=bytearray()
            for b in iter(lambda:f.read(1<<20),b''):
                d.update(b);count+=len(b)
                if n=='lifecycle.json':life.extend(b)
            need(count==e.size,'truncated receipt');files[n]={'bytes':count,'sha256':d.hexdigest()}
            if n=='lifecycle.json':lifecycle_raw=bytes(life)
    need(type(m) is dict and set(m)=={'version','kind','case','run','commit','result','visualReview','reason','files','missing'} and (m['version'],m['kind'],m['case'],m['run'],m['commit'])==(VERSION,KIND,CASE,run,commit) and files and m['files']==files and m['result'] in ('native-pass','fail') and set(files)<=set(allow_for(m['result'])) and m['missing']==sorted(set(allow_for(m['result']))-set(files)),'receipt manifest identity/inventory')
    if m['result']=='native-pass':need(not m['missing'] and m['reason'] is None and m['visualReview']=='pending' and type(report) is dict and report.get('commit')==commit and report.get('case')==CASE and report.get('visualReview')=='pending' and report.get('scope')=='structural-native-only' and report.get('version')==VERSION,'invalid structural receipt scope')
    else:need(m['result']=='fail' and m['visualReview']=='not-evaluated' and report is None and m['reason'] in ('native-lifecycle-incomplete','native-structural-gate-failed'),'invalid fail receipt')
    generated=generated_prefix(files,generated_raw,lifecycle_raw=lifecycle_raw)
    if m['result']=='native-pass':
        need(set(generated_raw)==set(GENERATED_STAGES) and report.get('generatedPlists')==generated,'positive generated report mismatch')
        bind_callback_report(report,files)
    if failure_detail is not None:
        need(m['result']=='fail','positive failure diagnostic');bind_failure_diagnostic(failure_detail,m['reason'],files)
    if manifest:return m
    return dict(result=m['result'],visualReview=m['visualReview'],semanticReplay='required' if m['result']=='native-pass' else 'not-claimed')

def replay_plain(repo,stream,run,commit):
    """Receiver after authenticated age decrypt into anonymous seekable stream.
    Private bounded flat temporary files only; no extraction to arbitrary path.
    """
    start=stream.tell();receipt=check_tar(stream,run,commit,manifest=True)
    if receipt['result']=='fail':return dict(result='fail',visualReview='not-evaluated',semanticReplay='not-claimed')
    stream.seek(start)
    with tempfile.TemporaryDirectory(prefix='d10-structural-private-') as d:
        out=Path(d).resolve();seen=set();declared=None
        with tarfile.open(fileobj=stream,mode='r|') as t:
            for e in t:
                n=e.name;need(n not in seen and (n in ALLOW or n=='manifest.json') and e.type==tarfile.REGTYPE and not e.linkname,'unsafe replay member');seen.add(n)
                limit=64<<10 if n=='manifest.json' else ALLOW[n];need(0<e.size<=limit,'replay member size')
                f=t.extractfile(e);need(f is not None,'missing replay member')
                if n=='manifest.json':continue
                fd=os.open(out/n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
                with os.fdopen(fd,'wb') as dest:
                    count=0;digest=hashlib.sha256()
                    for b in iter(lambda:f.read(1<<20),b''):count+=len(b);need(count<=limit,'replay member bound');dest.write(b);digest.update(b)
                    need(count==e.size and receipt['files'].get(n)=={'bytes':count,'sha256':digest.hexdigest()},'replay member digest drift')
        need(seen==set(ALLOW)|{'manifest.json'},'replay inventory drift')
        declared=json.loads((out/'structural.json').read_bytes(),object_pairs_hook=unique)
        # Ensure second pass is byte-identical to authenticated first pass.
        stream.seek(start);need(check_tar(stream,run,commit,manifest=True)==receipt,'receipt replay drift')
        actual=evaluate(repo,out,commit,capture=False);need(actual==declared,'structural semantic report mismatch')
        return dict(result='native-pass',visualReview='pending',semanticReplay='verified',scope='structural-native-only')
