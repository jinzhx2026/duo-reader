"""Exact source-only one-original EPUB16 restoration candidate, no native at import."""
import argparse,hashlib,json,math,os,re,subprocess as sp,sys,tempfile,time,types,uuid
from pathlib import Path
FOLDER='ci/epub8-first-readable-native-draft'
CASE='DuoReaderUITests/EPUBRootTests/testExportEPUBFirstReadable8AndReopen'
STEM='01-epub8-return';CLIPS=(STEM,)
PINS={
 'ci/epub-return-preflight-draft/preflight.py':'15668e9ac1dabdac5454c1d64cbb0e67aefc8de3383a4bf0d1598955bb548662',
 'ci/epub-d09/EPUBRootTests.swift':'08974b677712118207f285e2422f404f49163a6e60657a7f94d8cfc3346ce3ed',
 'ci/epub-d09/epub_d09.py':'ca12651d0c0934c5a1f2e2f677968c140d72cfc31134e41212ea06212e7de62a',
 'ci/epub-d09/run.sh':'d9497e74290ebc9b9c1333a517860d7c74f29485f86437a4b044951692de519b',
 'ci/d09/d09.py':'af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22',
 'ci/d09_original_gate.py':'fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a',
 'ci/record_phone_layout.py':'66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9',
 'ci/record_shelf76.py':'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c',
 'ci/phone_decode.swift':'b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5',
 'ci/cancel-decoder-preflight-draft/decoder.py':'26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710',
 'ci/original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5',
 'ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317',
 'ci/start-ab/ab.py':'9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2',
 'ci/epub-d09/build_fixture.py':'dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567',
 'ci/epub-d09/Courier.swift':'1057514e8ae62fd94c7deec1794ccd7d3ca63cab8dd3c81ee49fe6394e50910a',
 'ci/epub-d09/project.yml':'6c6503910d3f3c932f6febb590b46b244448af18b63b659c88737d3d5113d13a',
 'ci/epub-resume/position.patch':'63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2'}
TEST_POST='e5264ec14e28dc2dce446226bc5dd0d8175a37844255fae3ebccb1266a3779b2';DECODER_POST='da64038c9e521b640c4be92d3c0efeda536b927a4c8b96d6b05495aed3ea1c2f';RUNNER_POST='5fbbe61a3454069772c8a06bc16b31eb1df8bc8ad9fe032baf872431ff390ffa'
RECORDER_POST='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02'
STAGES=('enter','epub-ink-0','epub8-first-readable-before','epub8-record-before','epub-tools','epub8-at-close','epub-close','epub-return-stage-ready','epub-reopen-inventory','epub-reopen','epub8-first-readable-reopened')
TARGET=STAGES[3:]
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(s,a,b):need(s.count(a)==1,'exact transform anchor '+a[:60]);return s.replace(a,b)
def exact(repo,name):
    raw=sp.check_output(['git','--no-replace-objects','-C',str(repo),'show','HEAD:'+name]);need(sha(raw)==PINS[name],'exact tracked source '+name);return raw
def load(repo,name,raw=None):
    m=types.ModuleType('epub_target_'+Path(name).stem);m.__file__=str(repo/name);exec(compile(exact(repo,name) if raw is None else raw,str(repo/name),'exec'),m.__dict__);return m
def pin_clean(repo):
    for n,d in PINS.items():
        p=repo/n;need(p.resolve()==p and sha(p.read_bytes())==d and exact(repo,n)==p.read_bytes(),'source checkout drift '+n)
SOURCE='ci/epub8-first-readable-draft/check.py';SOURCE_SHA='6b8c2d42ab066f2f58a5e157f4edab4cfb71f590f2853af4fe50bd2d8fdbad62'
SOURCE_FREEZE='cfc800af118f55c1c500258fd8aacd0427321cca';SOURCE_TREE='57dda988e26e551d894891544d7ea2d93be92752'
BOOT='ci/epub-targeted-boot-retry-draft/boot_retry.py';BOOT_SHA='58c3da196816bf4e36c15c0d5792a329dc16621e93334cedbba34e2fead45de3'
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def frozen(repo,name,pin):
    p=repo/name;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==pin and git(repo,'show','HEAD:'+name)==raw,'exact native support '+name);return raw
def source(repo):
    need(git(repo,'rev-parse',SOURCE_FREEZE+'^{tree}').decode().strip()==SOURCE_TREE,'official target8 source tree')
    git(repo,'merge-base','--is-ancestor',SOURCE_FREEZE,'HEAD')
    raw=frozen(repo,SOURCE,SOURCE_SHA);need(raw==git(repo,'show',SOURCE_FREEZE+':'+SOURCE),'exact official source')
    m=load(repo,SOURCE,raw);m.verify(repo);need((m.POST,m.CASE,m.STEM,m.STAGES)==(TEST_POST,CASE,STEM,STAGES),'exact source identities');return m
def boot(repo):
    b=load(repo,BOOT,frozen(repo,BOOT,BOOT_SHA));b.context(repo);return b
def transform_test(repo):
    return source(repo).transform(repo)
def decoder_source(repo):
    original=exact(repo,'ci/phone_decode.swift').decode()
    text=once(original,'["01-categories", "02-tools"]',json.dumps(CLIPS))
    return once(text,'kCVPixelFormatType_32BGRA','kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange').encode()
def helper(repo):
    raw=exact(repo,'ci/cancel-decoder-preflight-draft/decoder.py').decode()
    text=once(raw,'SOURCE_SHA = "8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"','SOURCE_SHA = "'+DECODER_POST+'"')
    return load(repo,'ci/cancel-decoder-preflight-draft/decoder.py',text.encode())
def prepare(repo):
    pin_clean(repo)
    e=load(repo,'ci/epub-d09/epub_d09.py')
    e.prepare(combined=True,resume=True);e.prepare_hevc_capture()
    test=repo/'DuoReaderUITests/EPUBRootTests.swift';need(sha(test.read_bytes())==PINS['ci/epub-d09/EPUBRootTests.swift'],'exact copied test')
    raw=transform_test(repo);need(sha(raw)==TEST_POST,'exact targeted test postimage');test.write_bytes(raw)
    d=repo/'ci/phone_decode.swift';need(sha(d.read_bytes())=='8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5','exact prior HEVC decoder postimage')
    raw=decoder_source(repo);need(sha(raw)==DECODER_POST,'exact targeted decoder source');d.write_bytes(raw)
def first_wait(test,folder,pattern,since):
    # The first signal now occurs after the original full donor/import/spine
    # route. Preserve all UI waits; enlarge only host first-signal allowance.
    # The unchanged recorder's separate clip-end wait remains 650 seconds.
    limit=time.monotonic()+1200
    while time.monotonic()<limit:
        paths=[p for p in folder.glob(pattern) if p.stat().st_mtime>=since]
        need(len(paths)<=1,'multiple active target UI runners')
        if paths:return paths[0]
        need(test.poll() is None,'XCTest exited before actual target')
        time.sleep(.1)
    raise TimeoutError('target first signal')
def record(repo,bundle):
    # Exact old one-phone recorder and raw HEVC process. Adapt only literal
    # first-marker path and explicitly separate single-case/clip identity.
    for path,digest in (('ci/record_shelf76.py',RECORDER_POST),('ci/record_phone_layout.py',PINS['ci/record_phone_layout.py']),('DuoReaderUITests/EPUBRootTests.swift',TEST_POST),('ci/phone_decode.swift',DECODER_POST)):
        p=repo/path;need(p.resolve()==p and sha(p.read_bytes())==digest,'exact prepared target source '+path)
    raw=exact(repo,'ci/d09/d09.py').decode()
    raw=once(raw,'*/Documents/phone-layout-*/01-export.start','*/Documents/phone-layout-*/'+STEM+'.start')
    raw=once(raw,'            pattern = "*/Documents/phone-layout-*/'+STEM+'.start"','            return target_first_wait(test, folder, "*/Documents/phone-layout-*/'+STEM+'.start", since)')
    m=load(repo,'ci/d09/d09.py',raw.encode());m.CASE=CASE;m.CLIPS=CLIPS;m.target_first_wait=first_wait
    print("D09_EPUB8_NATIVE_SOURCE",TEST_POST,flush=True)
    m.record(bundle)
def run_source(repo):
    text=exact(repo,'ci/epub-d09/run.sh').decode()
    # This path is only invoked by the disposable wrapper with --resume-hevc.
    a='python3 -I -B ci/epub-d09/epub_d09.py "$prepare"\nif [[ "$capture" = hevc ]]; then\n  python3 -I -B ci/epub-d09/epub_d09.py capture-hevc\nfi'
    text=once(text,a,'test "$capture" = hevc && test "$suffix" = "-resume"\npython3 -I -B '+FOLDER+'/target.py prepare')
    text=once(text,'PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)','python3 -I -B '+FOLDER+'/target.py compile\nPHONE_UDID=$(python3 -B ci/record_phone_layout.py create)')
    text=once(text,'r={}\nab.cleanup_device','r={"udid":os.environ["PHONE_UDID"]}\nab.cleanup_device')
    text=once(text,'ab.boot_device(os.environ["PHONE_UDID"],r,ph)','ab.boot_device(os.environ["PHONE_UDID"],r,ph,retry_list=True)')
    text=once(text,'python3 -I -B ci/epub-d09/epub_d09.py record "$1"','python3 -I -B '+FOLDER+'/target.py record "$1"')
    text=once(text,'python3 -I -B ci/epub-d09/epub_d09.py "collect$suffix"','python3 -I -B '+FOLDER+'/target.py collect')
    text=once(text,'xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1','xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1\nxcrun xcresulttool get test-results tests --path "$out/Phone.xcresult" > "$out/native-tests.json" || rc=1')
    h=load(repo,'ci/cancel-decoder-preflight-draft/decoder.py')
    text=once(text,h.OLD,'  python3 -I -B '+FOLDER+'/target.py decode\n')
    text=once(text,'  python3 -I -B ci/epub-d09/epub_d09.py validate-resume-hevc','  python3 -I -B '+FOLDER+'/target.py verify')
    start="python3 -I -B - <<'BOOT_D09'\n";end="\nBOOT_D09\n"
    need(text.count(start)==text.count(end)==1,'exact boot block')
    before,rest=text.split(start,1);body,after=rest.split(end,1)
    old=boot(repo).module(repo,boot(repo).TARGET).run_source(repo).decode()
    need(body==old.split(start,1)[1].split(end,1)[0],'exact prior boot block')
    text=before+'python3 -I -B '+BOOT+' boot --udid "$PHONE_UDID"\n'+after
    return text.encode()
def marks(raw):
    d=[]
    for line in raw.decode('utf8','strict').splitlines():
        m=re.fullmatch(r'D09 ('+'|'.join(re.escape(x) for x in dict.fromkeys(STAGES))+r') ([0-9.]+)',line)
        if m:d.append((m[1],float(m[2])))
    need(tuple(n for n,t in d)==STAGES and all(math.isfinite(t) and t>0 for n,t in d) and all(a[1]<b[1] for a,b in zip(d,d[1:])),'full exact EPUB target stages absent/reordered')
    source_log_check(raw)
    return d
def source_log_check(raw):
    need(not re.search(rb'^D09 (?:epub-ink-15|epub-spine-order|epub-target-before|epub-nonzero-reopened) ',raw,re.M),'old target16 marks')
def interval(rows,events,pts):
    need([e.get('phase') for e in events]==['request','ready','released','result','stop','original'] and all(e.get('clip')==STEM for e in events),'one exact target event sequence')
    req,ready,release,result,stop,original=events
    def num(x):need(type(x) in (float,int) and math.isfinite(x),'invalid capture timing');return x
    times=[num(e['epoch']) for e in events];start=num(req['runner']);end=num(result['runner']);target=[t for n,t in rows[3:]]
    need(rows[2][1]<=start<=times[0]<=times[1]<=times[2]<=target[0]<=target[-1]<=end<=times[3]<=times[4]<=times[5],'target actions outside actual recorder handshake')
    need(0<=times[4]-times[0]<=330,'target capture not bounded to short restoration route')
    need(len(pts)>1 and -.01<=pts[0]<=1.0 and pts[-1]-pts[0]>=max(target[-1]-target[0],end-times[2])-2 and pts[-1]-pts[0]<=times[4]-times[0]+5,'original capture span does not cover target actions')
    return dict(scope='same-session-first-readable-epub8-only',visualReview='pending',targetStart=target[0],targetEnd=target[-1],captureSpan=pts[-1]-pts[0])
def state_paths(e):
    return {'Library/Application Support/Collection/'+e.DIGEST+'.epub':len(e.fixture()),
            'Library/Application Support/Collection/index.json':2<<20,
            'Library/Preferences/com.jin.duoreader.plist':4<<20,
            **{'tmp/d09-'+n:64 for n in ('selected','handoff','created','dismissed','epub-close-anchor','epub-restored-anchor')}}
def state_checks(repo,e,data):
    flags=source(repo).record_receipt(repo,data)['recordFlags'].copy()
    flags['lifecycle']={n:e.d09.lifecycle_marker(data/'tmp'/('d09-'+n),n=='selected') for n in ('handoff','created','cancelled','dismissed','selected')}
    if not e.d09.absent(data/'tmp/d09-cancelled'):flags['lifecycle']['cancelled']=True
    e.successful_checks(flags,resume=True);return flags
def state_replay(repo,out):
    e=load(repo,'ci/epub-d09/epub_d09.py');data=out/'target-state';paths=state_paths(e)
    need(data.resolve()==data and data.is_dir(),'exact target state directory')
    files={str(p.relative_to(data)) for p in data.rglob('*') if not p.is_dir() or p.is_symlink()}
    need(files==set(paths),'exact target raw state inventory')
    for n,limit in paths.items():
        p=data/n;need(p.resolve()==p,'linked target state');e.d09.evidence_file(p,limit)
    return state_checks(repo,e,data)
def container_binding(u,raw):
    need(type(u) is str and str(uuid.UUID(u)).upper()==u and type(raw) is str,'exact owned UUID')
    p=Path(raw);need(p.is_absolute() and str(p)==raw and '..' not in p.parts and p.parts[-7:-1]==('Devices',u,'data','Containers','Data','Application') and str(uuid.UUID(p.name)).upper()==p.name,'exact owned container path')
    return dict(udid=u,container=p.name,bundle='com.jin.duoreader',path=raw)
def replay_container(log,udid):
    rows=re.findall(r'^D09_EPUB8_CONTAINER (\{[^\n]+\})$',log.decode(),re.M)
    need(len(rows)==1,'exact actual owned container marker')
    x=json.loads(rows[0],object_pairs_hook=lambda rows: unique(rows))
    need(x==container_binding(udid,x['path']),'exact owner/container binding')
    return x
def unique(rows):
    d={}
    for k,v in rows:need(k not in d,'duplicate binding key');d[k]=v
    return d
def collect(repo):
    # Same read-only actual app container and exact historic storage checks;
    # additionally retain just the raw allowlisted files for independent replay.
    e=load(repo,'ci/epub-d09/epub_d09.py');u=os.environ['PHONE_UDID'];uuid.UUID(u)
    raw=sp.check_output(['xcrun','simctl','get_app_container',u,'com.jin.duoreader','data'],text=True,timeout=60).strip();data=Path(raw).resolve()
    container_path=raw;binding=container_binding(u,raw);need(str(data)==raw and data.is_dir(),'exact target app container')
    flags=state_checks(repo,e,data);out=repo/'citation-proof';dest=out/'target-state';dest.mkdir(mode=0o700)
    paths=state_paths(e)
    for n,limit in paths.items():
        p=data/n;need(p.resolve()==p,'linked actual target state');raw=e.d09.evidence_file(p,limit);d=dest/n;d.parent.mkdir(parents=True,exist_ok=True)
        with d.open('xb') as f:f.write(raw)
    need(state_replay(repo,out)==flags==state_checks(repo,e,data) and all(e.d09.evidence_file(data/n,limit)==e.d09.evidence_file(dest/n,limit) for n,limit in paths.items()),'actual target state changed during capture')
    need(sp.check_output(['xcrun','simctl','get_app_container',u,'com.jin.duoreader','data'],text=True,timeout=60).strip()==container_path,'app container changed')
    print('D09_EPUB8_CONTAINER',json.dumps(binding,sort_keys=True),flush=True)
    with (out/'checks.json').open('x') as f:json.dump(flags,f,sort_keys=True,separators=(',',':'))

def module_gate(repo):
    g=load(repo,'ci/d09_original_gate.py');g.CLIPS=CLIPS;g.CASES={CASE}
    # Only original-event/parser functions are reused. Never call old two-clip
    # full verify/manifest path or label old D09-1 receipt for this target.
    return g
def invocation(log,udid):
    import shlex
    commands=[]
    for line in log.decode('utf8','strict').splitlines():
        line=line.strip()
        if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',line):
            a=shlex.split(line)
            if Path(a[0]).name=='xcodebuild' and a[1:2]==['test-without-building']:commands.append(a)
    need(len(commands)==1,'actual target native invocation absent');a=commands[0]
    need([x for x in a if x.startswith('-only-testing:')]==['-only-testing:'+CASE],'actual targeted XCTest invocation case')
    for k,v in (('-destination','platform=iOS Simulator,id='+udid),('-parallel-testing-enabled','NO')):need(a.count(k)==1 and a[a.index(k)+1]==v,'actual target invocation device')
    for k,v in (('-xctestrun','DuoReader_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):need(a.count(k)==1 and Path(a[a.index(k)+1]).name==v,'actual target invocation path')

def evaluate(repo,out,*,live=False):
    g=module_gate(repo);out=Path(out).resolve();e=load(repo,'ci/epub-d09/epub_d09.py')
    g.d09.require(out.is_dir() and not out.is_symlink() and {p.name for p in out.iterdir() if p.suffix.lower() in ('.mp4','.mov','.m4v')}=={STEM+'.mp4'},'one untouched target original required')
    checks=g.d09.read_json(out/'checks.json');e.successful_checks(checks,resume=True);need(state_replay(repo,out)==checks,'actual raw target state replay mismatch')
    screen=g.read_phone(out,CASE);phone=g.d09.read_json(out/'phone.json');summary=g.d09.read_json(out/'summary.json')
    structural=load(repo,'ci/archive-live-generated-v5-draft/structural.py');structural.CASE=CASE
    structural.actual_tests(g.d09.evidence_file(out/'native-tests.json',2<<20),summary,dict(phone,name='PhoneLayout'))
    digests=g.original_events(out,screen);pts=g.decoder_rows(g.d09.evidence_file(out/'pts.txt',4<<20))[STEM]
    log=g.d09.evidence_file(out/'run.log',8<<20);rows=marks(log);invocation(log,phone['udid']);container=replay_container(log,phone['udid']);source(repo).stage_receipt(log.decode(),source(repo).record_receipt(repo,out/'target-state'))
    events=[json.loads(row,object_pairs_hook=g.d09.unique_pairs) for row in g.d09.evidence_file(out/'clips.jsonl',128<<10).decode().splitlines()]
    report=interval(rows,events,pts)
    native=g.raw_table.verify(out/(STEM+'.mp4'),pts,g.PIXELS,hevc=True)
    need((out/(STEM+'.mp4')).lstat().st_size==digests[STEM][0] and g.d09.movie_digest(out/(STEM+'.mp4'))==digests[STEM][1],'target original changed during strict gate')
    text=log.decode();need(re.findall(r'^D09_EPUB8_NATIVE_SOURCE ([a-f0-9]{64})$',text,re.M)==[TEST_POST],'exact native target source marker');begin=re.findall(r'^D09 DECODER_PREFLIGHT_BEGIN$',text,re.M);compiled=re.findall(r'^D09 DECODER_PREFLIGHT_OK (\{[^\n]+\})$',text,re.M);executed=re.findall(r'^D09 PREFLIGHT_DECODER_EXECUTED (\{[^\n]+\})$',text,re.M)
    need(len(begin)==len(compiled)==len(executed)==1,'target decoder binding')
    binding=json.loads(compiled[0],object_pairs_hook=g.d09.unique_pairs)
    need(binding==json.loads(executed[0],object_pairs_hook=g.d09.unique_pairs) and set(binding)=={'source_sha256','toolchain_sha256','binary_sha256'} and binding['source_sha256']==DECODER_POST==sha(decoder_source(repo)) and binding['toolchain_sha256']==sha(g.d09.evidence_file(out/'toolchain.txt',1024)) and re.fullmatch(r'[a-f0-9]{64}',binding['binary_sha256']),'target decoder source/toolchain/log binding')
    if live:
        h=helper(repo);need(h.decoder_binding(repo,h.folder_from_env())[1]==binding,'live exact decoder executable binding')
    need(text.index('D09 DECODER_PREFLIGHT_BEGIN')<text.index('D09 DECODER_PREFLIGHT_OK')<text.index('D09 enter ')<text.index('D09 epub8-first-readable-reopened ')<text.index('D09 PREFLIGHT_DECODER_EXECUTED'),'precompile/target/decode order')
    # Gate output is private only. Independent future receipt will bind this
    # report to raw evidence and rerun exact original verification.
    report.update(original=dict(bytes=digests[STEM][0],sha256=digests[STEM][1]),samples=native,decoder=binding,case=CASE,container=container,maxGap=max(b-a for a,b in zip(pts,pts[1:])))
    return report
def verify(repo):
    out=repo/'citation-proof';report=evaluate(repo,out,live=True)
    with (out/'target-check.json').open('x') as f:json.dump(report,f,sort_keys=True,separators=(',',':'))
def cleanup(repo,out=None):
    out=repo/'citation-proof' if out is None else Path(out).resolve();g=module_gate(repo);log=g.d09.evidence_file(out/'run.log',8<<20).decode();lines=re.findall(r'^D09_CLEANUP (\{[^\n]+\})$',log,re.M)
    need(len(lines)==1,'actual cleanup absent');row=json.loads(lines[0],object_pairs_hook=g.d09.unique_pairs);phone=g.d09.read_json(out/'phone.json')
    stops=[json.loads(x,object_pairs_hook=g.d09.unique_pairs) for x in g.d09.evidence_file(out/'clips.jsonl',128<<10).decode().splitlines()];stops=[x['epoch'] for x in stops if x.get('phase')=='stop' and x.get('clip')==STEM]
    need(len(stops)==1 and row.get('udid')==phone['udid'] and row.get('cleanupConfirmed') is True and type(row.get('cleanupBegins')) in (int,float) and math.isfinite(row['cleanupBegins']) and row['cleanupBegins']>=stops[0] and not ({'shutdown','delete','cleanupVerify'}&set(row.get('missing',{}))),'exact target UUID cleanup unconfirmed')
    return row
def disposable(repo):
    need(not sp.check_output(['git','status','--short','--untracked-files=all'],cwd=repo) and not os.path.lexists(repo/'citation-proof'),'clean fresh disposable checkout')
    pin_clean(repo);raw=run_source(repo);need(sha(raw)==RUNNER_POST,'exact target runner postimage')
    old=os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix='epub8-target-') as folder:
            top=Path(folder).resolve();bound=top/'bound';bound.mkdir(mode=0o700);runner=top/'run.sh';runner.write_bytes(raw)
            h=helper(repo);sp.run(['bash',str(runner),'--resume-hevc'],cwd=repo,env=dict(os.environ,**{h.ENV:str(bound)}),check=True)
        row=cleanup(repo);boot(repo).verify_boot((repo/"citation-proof/run.log").read_bytes(),row["udid"])
    finally:os.umask(old)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','record','compile','decode','collect','verify','run-disposable'));p.add_argument('bundle',nargs='?');a=p.parse_args();repo=Path.cwd().resolve()
    if a.mode=='record':record(repo,a.bundle)
    elif a.mode in ('compile','decode'):
        h=helper(repo);(h.compile_decoder if a.mode=='compile' else h.decode_originals)(repo,h.folder_from_env())
    else:{'prepare':prepare,'collect':collect,'verify':verify,'run-disposable':disposable}[a.mode](repo)
