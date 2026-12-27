"""Dormant F05 direct chooser actual lifecycle; distinct nine-state replay."""
import hashlib,math,os,plistlib,re,signal,stat,subprocess as sp,sys,time,types
from pathlib import Path
import prepare
DECODER_HELPER='ci/cancel-decoder-preflight-draft/decoder.py';DECODER_HELPER_SHA='26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710'
PINS={'ci/f04-native-host-draft/state.py':'dd3c66bce8386a80dfadc3cd05fc825de86c8dfddc36ba3b13486a0e4d5d5432','ci/f04-native-host-draft/host.py':'c09e2900933d356caa21b0a170f2669dc7c0cae55611c65cee93cae04451533d','ci/f04-native-host-draft/lifecycle.py':'d874422d732cf849c72ef98368c987b2091f582e1c9eb1efc3405afec22c3af2'}
CASE=prepare.CASE;STAGES=prepare.STAGES;STEM='01-f05-direct'
NORTH='a08a203b7bcadadb21d57ee1f11727211a53279dc907995d7040532271ae6fe2'
SOUTH='3c09063abdf48f8895bbfbf22f84ae3157e44a40cec342e71afa9f79333e0b5e'
CHANGED='fb8d4736c424eee52e6c9505d1d56592e2e80a557bf0c9984fccaf0d57537161'
QUOTES={NORTH:'灯塔与航线记录北岸。',SOUTH:'灯塔与航线记录南岸。'}
HOST_POST='5f852da2733c1a954e1458fb8279464ee9715a1726b68f72f82674c2654dea06';LIFE_POST='b08065aba938ed2b084875cfa75757e57e5b406261404a1988d0972bd20c8628'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def source(repo,name):
    p=repo/name;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==PINS[name],'exact reviewed shared host source '+name);return raw
def load(raw,path,name):
    m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def state_module(repo):
    p='ci/f04-native-host-draft/state.py';s=load(source(repo,p),repo/p,'f05_direct_state');s.STAGES=STAGES;s.ORIGINALS=(NORTH,SOUTH)
    def invariant(rows,stage):
        need(set(rows)=={'catalog','fixture','prefs',NORTH,SOUTH},'exact F05 snapshot inventory')
        cat=s.jsonobj(rows['catalog']);need(type(cat) is dict and type(cat.get('volumes')) is list and len(cat['volumes'])==2 and cat.get('removed') in (None,[]) and cat.get('bin') in (None,[]),'actual isolated F05 catalog')
        need({x.get('id') for x in cat['volumes']}=={NORTH,SOUTH},'actual same-title distinct source IDs')
        for x in cat['volumes']:
            need(x['file']==x['id']+'.epub' and x['title']=='航迹' and x.get('author')=='自编','actual exact same-name catalog sources')
        prefs=plistlib.loads(rows['prefs']);fixture=plistlib.loads(rows['fixture']);keys={'owned.'+d+x for d in (NORTH,SOUTH) for x in ('','.paragraph')}
        need(type(prefs) is dict and type(fixture) is dict and set(k for k in prefs if k.startswith('owned.'))==keys,'actual isolated F05 preference keys')
        need(set(fixture)==keys|{'catalog','owned.'+NORTH+'.source','owned.'+SOUTH+'.source'} and fixture['catalog']==rows['catalog'],'actual immutable F05 baseline evidence')
        result={'catalog':rows['catalog'],'fixture':rows['fixture']}
        for d in (NORTH,SOUTH):
            k='owned.'+d
            need(sha(fixture[k+'.source'])==d and sha(rows[d])==(CHANGED if d==SOUTH and stage=='stale-south' else d),'actual original or exact selected stale replacement')
            need(fixture[k]==prefs[k] and fixture[k+'.paragraph']==b'Optional(1)' and type(prefs[k+'.paragraph']) is int and prefs[k+'.paragraph']==1,'actual original record/anchor unchanged')
            rec=s.jsonobj(prefs[k]);need(rec.get('page')==1 and rec.get('paragraphCount')==2 and rec.get('bookmarks')==[1] and rec.get('visited')==[0] and rec.get('annotations') in (None,{}) and rec.get('savedPassages') in (None,[]),'actual exact seeded record unchanged')
            ex=rec.get('extracts');need(type(ex) is list and len(ex)==1 and ex[0].get('index')==0 and ex[0].get('text')==QUOTES[d] and ex[0].get('capturedRevision')=='import-1:'+d and ex[0].get('terms')==['灯塔','航线'] and ex[0].get('dwellRevision') is None,'exact seeded visited excerpt, not dwell claim')
            result[d]=fixture[k+'.source'];result[k]=prefs[k];result[k+'.paragraph']=prefs[k+'.paragraph']
        return result
    def validate_prefix(snapshots):
        need(tuple(snapshots)==STAGES[:len(snapshots)] and 1<=len(snapshots)<=len(STAGES),'exact F05 checkpoint order')
        baseline=None
        for stage,rows in snapshots.items():
            current=invariant(rows,stage)
            if baseline is None:baseline=current
            need(current==baseline,'actual direct chooser original/catalog/record/anchor changed')
        return dict(scope='actual-seeded-f05-direct-read-only-state',stages=len(snapshots),sourceDigests=[NORTH,SOUTH])
    s.invariant=invariant;s.validate_prefix=validate_prefix;return s
def once(s,a,b,n=1):need(s.count(a)==n,'exact reviewed shared source anchor '+a[:55]);return s.replace(a,b)
def host_source(repo):
    s=source(repo,'ci/f04-native-host-draft/host.py').decode()
    s=once(s,'DuoReaderUITests/DecisionFailClosedTests/testUnreadableDecisionHidesManualGroup',CASE)
    s=once(s,'DuoF04-','DuoF05Direct-',2);s=once(s,'f04-native-','f05-direct-',4);s=once(s,"'f04-state'","'f05-direct-state'",2)
    s=once(s,'IsolatedF04Invalid','IsolatedF05TopicSource',2);s=once(s,'f04-acceptance-before.plist','f05-direct-before.plist',2)
    s=once(s,",'decision':64<<10",'');s=once(s,",'decision':root/'citation-decisions-v1.json'",'')
    return s.replace('F04','F05 direct').encode()
def lifecycle_source(repo):
    s=source(repo,'ci/f04-native-host-draft/lifecycle.py').decode()
    s=once(s,'DecisionFailClosedTests testUnreadableDecisionHidesManualGroup','F05DirectTopicTests testDirectSourceChooser')
    s=once(s,"'DuoF04-'","'DuoF05Direct-'")
    s=once(s,"'01-f04'","'"+STEM+"'");s=once(s,"'01-f04.mp4'","'"+STEM+".mp4'");s=once(s,'b\'"01-f04"\'','b\'"'+STEM+'"\'')
    s=once(s,"result['stages']==7","result['stages']=="+str(len(STAGES)));s=once(s,"replayed['stages']==7","replayed['stages']=="+str(len(STAGES)))
    s=once(s,"scope='structural-only',checkpoints=7","scope='structural-f05-direct-only',checkpoints="+str(len(STAGES)))
    s=once(s,"manifest=prep.prepare(repo,build);save('source-manifest.json',manifest);u=lease.create();event('created',udid=u,name=lease.name)",
           "manifest=prep.prepare(repo,build);save('source-manifest.json',manifest);original=original_adapter(repo,h);bound=precompile_original(repo,out,h,original);u=lease.create();event('created',udid=u,name=lease.name)")
    s=once(s,"original.decode_original(repo,out);samples=original.verify_samples(repo,out,recorded_identity=recorded)",
           "decode_precompiled(repo,out,h,original,bound);samples=original.verify_samples(repo,out,recorded_identity=recorded)")
    a="st.need(all(start-2<=t<=cap<=ack<=finish+2 for t,cap,ack in replayed['checkpointEpochs'].values()),'actual F04 checkpoint window')"
    s=once(s,a,a+";marker_binding(h.read(out,out/'xctest.log',32<<20),replayed['checkpointEpochs'])")
    a="st.need(pts[-1]-pts[0]>=finish-start-2 and pts[-1]-pts[0]<=rec_stop-rec_start+5,"
    b="ready=next(e['epoch'] for e in events if e['event']=='record-ready');st.need(-.01<=pts[0]<=1. and pts[-1]-pts[0]>=max(finish-start,replayed['checkpointEpochs'][st.STAGES[-1]][1]-ready)-2 and pts[-1]-pts[0]<=rec_stop-rec_start+5,"
    s=once(s,a,b)
    return s.replace('F04','F05 direct').encode()
def native_toolchain(h):
    return [*h.command(['xcodebuild','-version']).splitlines(),h.command(['xcrun','--sdk','iphonesimulator','--show-sdk-version'])]
TOOLCHAIN=['Xcode 27.3','Build version 27C47','27.3']
def compile_owned(repo,command):
    path=repo/DECODER_HELPER;raw=path.read_bytes();need(path.resolve()==path and sha(raw)==DECODER_HELPER_SHA,'exact original preflight compiler helper')
    helper=load(raw,path,'f05_exact_decoder_compiler');helper.exact_compile(command,repo,300)
def binary_sha(h,folder,path):
    need(path.stat().st_mode&stat.S_IXUSR,'precompiled decoder not executable')
    return h.sha(h.read(folder,path,64<<20))
def precompile_original(repo,out,h,original,*,compiler=compile_owned,toolchain=None):
    # Exact same Swift source and flags as original.decode_original, compiled
    # before any native device is created. No media exists or is altered.
    tc=native_toolchain(h) if toolchain is None else toolchain;need(tc==TOOLCHAIN,'exact F05 decoder toolchain')
    folder=out/'decoder-bound';folder.mkdir(mode=0o700);h.private_dir(folder)
    src=original.decoder_source(repo);sourcefile=folder/'Decode.swift';binary=folder/'decode'
    h.store(folder,sourcefile,src,2<<20);compiler(repo,['xcrun','swiftc','-O',str(sourcefile),'-o',str(binary)])
    need(h.read(folder,sourcefile,2<<20)==src and (native_toolchain(h) if toolchain is None else toolchain)==tc,'precompile input drift')
    meta=dict(version='F05-DECODER-PREFLIGHT-1',sourceSHA256=h.sha(src),binarySHA256=binary_sha(h,folder,binary),toolchain=tc,architecture='arm64',compiledAt=time.time())
    h.store(out,out/'precompile.json',h.canonical(meta),4096);return meta
def decode_owned(binary,out,stream):
    proc=sp.Popen([str(binary),str(out)],stdout=stream,start_new_session=True)
    try:need(proc.wait(timeout=900)==0,'actual precompiled decoder exit')
    except BaseException:
        if proc.poll() is None:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            proc.wait(timeout=15)
        raise
def decode_precompiled(repo,out,h,original,bound,*,decoder=decode_owned,toolchain=None):
    folder=out/'decoder-bound';binary=folder/'decode';src=original.decoder_source(repo);tc=native_toolchain(h) if toolchain is None else toolchain
    def check():
        need(tc==TOOLCHAIN and (native_toolchain(h) if toolchain is None else toolchain)==tc and bound['toolchain']==tc and bound['sourceSHA256']==h.sha(src) and bound['binarySHA256']==binary_sha(h,folder,binary) and h.read(folder,folder/'Decode.swift',2<<20)==src,'actual precompiled decoder binding changed')
    need(jsonobj(h.read(out,out/'precompile.json',4096))==bound,'actual precompile report changed');check()
    before=original.identity(out);ledger=out/'pts.txt';need(not ledger.exists() and not (out/'decoder.json').exists(),'fresh actual decoder output')
    with ledger.open('xb') as stream:decoder(binary,out,stream)
    raw=h.read(out,ledger,64<<20);original.rows(raw);check();need(original.identity(out)==before,'actual movie changed during decode')
    report=dict(sourceSHA256=h.sha(src),original=before,ledgerSHA256=h.sha(raw),toolchain=tc,architecture='arm64')
    h.store(out,out/'decoder.json',h.canonical(report),4096)
    h.store(out,out/'precompile-used.json',h.canonical(dict(binding=bound,decodedAt=time.time(),original=before,ledgerSHA256=h.sha(raw))),4096)
def jsonobj(raw):
    import json
    def unique(rows):
        d={}
        for k,v in rows:need(k not in d,'duplicate decoder key');d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=unique)
def verify_precompile(repo,out,h,original,events):
    b=jsonobj(h.read(out,out/'precompile.json',4096));u=jsonobj(h.read(out,out/'precompile-used.json',4096));d=jsonobj(h.read(out,out/'decoder.json',4096))
    need(type(b) is dict and set(b)=={'version','sourceSHA256','binarySHA256','toolchain','architecture','compiledAt'} and b['version']=='F05-DECODER-PREFLIGHT-1' and b['sourceSHA256']==sha(original.decoder_source(repo))==d['sourceSHA256'] and re.fullmatch('[0-9a-f]{64}',b['binarySHA256']) and b['toolchain']==d['toolchain']==TOOLCHAIN and b['architecture']==d['architecture']=='arm64','exact precompiled source/binary/toolchain report')
    need(type(u) is dict and set(u)=={'binding','decodedAt','original','ledgerSHA256'} and u['binding']==b and u['original']==d['original'] and u['ledgerSHA256']==d['ledgerSHA256'],'actual precompiled decoder usage binding')
    created=next(e['epoch'] for e in events if e['event']=='created');stop=next(e['epoch'] for e in events if e['event']=='record-stop');replayed=next(e['epoch'] for e in events if e['event']=='state-and-original-replay')
    need(type(b['compiledAt']) in (float,int) and math.isfinite(b['compiledAt']) and type(u['decodedAt']) in (float,int) and math.isfinite(u['decodedAt']) and 0<b['compiledAt']<created<stop<=u['decodedAt']<=replayed,'actual precompiled decoder event chronology')
    return b
def marker_binding(log,times):
    marks=[]
    for line in log.decode('utf8','strict').splitlines():
        m=re.fullmatch(r'\s*F05_DIRECT_STAGE ([a-z-]+) ([0-9.]+)\s*',line)
        if m:
            value=float(m[2]);need(math.isfinite(value) and value>0,'actual F05 marker time');marks.append((m[1],value))
    need(tuple(n for n,t in marks)==STAGES and all(a[1]<b[1] for a,b in zip(marks,marks[1:])),'actual direct-source UI marker order')
    need(all(times[n][0]==t for n,t in marks),'actual F05 request/marker mismatch')
    return dict(scope='actual-seeded-ui-markers-not-optical-review',stages=list(STAGES))
def modules(repo):
    repo=Path(repo).resolve();state=state_module(repo);raw=host_source(repo);life=lifecycle_source(repo)
    need(sha(raw)==HOST_POST and sha(life)==LIFE_POST,'exact F05 derived host/lifecycle postimages')
    previous={k:sys.modules.get(k) for k in ('state','host','prepare_runner')}
    try:
        sys.modules['state']=state;host=load(raw,repo/'ci/f04-native-host-draft/host.py','f05_direct_host');sys.modules['host']=host
        old_replay=host.replay
        def replay(h,out,identity):
            result=old_replay(h,out,identity);times=[result['checkpointEpochs'][n] for n in STAGES]
            need(all(a[1]<=b[0] for a,b in zip(times,times[1:])),'checkpoint overlap before prior capture')
            return result
        host.replay=replay;sys.modules['prepare_runner']=prepare
        l=types.ModuleType('f05_direct_lifecycle');l.__file__=str(repo/'ci/f04-native-host-draft/lifecycle.py');l.marker_binding=marker_binding;l.precompile_original=precompile_original;l.decode_precompiled=decode_precompiled;exec(compile(life,l.__file__,'exec'),l.__dict__)
    finally:
        for k,v in previous.items():
            if v is None:sys.modules.pop(k,None)
            else:sys.modules[k]=v
    need(host.CASE==l.CASE==CASE and l.st is state and l.fhost is host,'exact F05 host/lifecycle case')
    return dict(state=state,host=host,lifecycle=l)
def compile_lifecycle(repo):return modules(repo)['lifecycle']
