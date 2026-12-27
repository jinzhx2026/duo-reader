"""Dormant EPUB16 exact terminal XCTest witness, never invokes native on import."""
import argparse,ast,hashlib,json,math,os,re,stat,subprocess as sp,sys,tempfile,time,types,uuid
from pathlib import Path
FOLDER='ci/epub16-prequit-witness-draft'
BOUNDARY='ci/epub16-boundary-recovery-draft/capture.py';BOUNDARY_SHA='b85f478918d33d2093cd783e296c0a8d7e22691746c9b8439e87f0c9226dc9b4'
BOOT='ci/epub-targeted-boot-retry-draft/boot_retry.py';BOOT_SHA='58c3da196816bf4e36c15c0d5792a329dc16621e93334cedbba34e2fead45de3'
OLD_RUNNER='41383b5bee414d22756de0e6e478e3b4567ee8e5f3e81dbb543b7d615baa7ea4'
NEW_RUNNER='f7823e45419f0a342457985fdc6e6274a4b8efa3bd7552c3db837ced19cde6f7';NEW_TEST='8e7a774f0d1e07248991d2f7d343e7a8c663bd55932959c3d043277c0d67a6f1';NEW_CLIP='ae8b2973d3af94365b4bd3d507a2381bfc059ee46844832d6b1187ff69de11b9'
STEM='01-epub16-return';CASE='DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndTargetedReopen'
AUDIT='prequit-witness.jsonl';POST='prequit-final.png';REPLY='prequit-final-reply.json';LIMIT=16<<20
PHASES=('spawn','ready','release-before','release-after','result','after-begin','after-end','sigint','exit','owned-group-absent')
WITNESS_SWIFT='''            var witnessed = false
            let witnessRequest = file.appendingPathExtension("witness-request")
            let witnessPNG = file.appendingPathExtension("witness-png")
            let witnessDone = file.appendingPathExtension("witness-done")
'''
WITNESS_LOOP='''                if clip == "01-epub16-return", phase == "end", !witnessed,
                   FileManager.default.fileExists(atPath: witnessRequest.path) {
                    let nonceData = try Data(contentsOf: witnessRequest)
                    guard nonceData.count == 36, let nonce = String(data: nonceData, encoding: .utf8),
                          UUID(uuidString: nonce)?.uuidString == nonce,
                          !FileManager.default.fileExists(atPath: witnessPNG.path),
                          !FileManager.default.fileExists(atPath: witnessDone.path) else {
                        throw NSError(domain: "D09PrequitWitness", code: 1)
                    }
                    let screenCount = XCUIScreen.screens.count
                    guard screenCount == 1 else { throw NSError(domain: "D09PrequitWitness", code: 4) }
                    let began = Date().timeIntervalSince1970
                    let uptimeBegan = ProcessInfo.processInfo.systemUptime
                    let png = XCUIScreen.main.screenshot().pngRepresentation
                    let captured = Date().timeIntervalSince1970
                    let uptimeCaptured = ProcessInfo.processInfo.systemUptime
                    guard !png.isEmpty, png.count <= 16 * 1024 * 1024 else {
                        throw NSError(domain: "D09PrequitWitness", code: 2)
                    }
                    try png.write(to: witnessPNG, options: .atomic)
                    let reply: [String: Any] = ["nonce": nonce, "began": began, "captured": captured,
                        "uptimeBegan": uptimeBegan, "uptimeCaptured": uptimeCaptured, "bytes": png.count, "screenCount": screenCount]
                    let raw = try JSONSerialization.data(withJSONObject: reply, options: [.sortedKeys])
                    try raw.write(to: witnessDone, options: .atomic)
                    witnessed = true
                }
'''
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(repo,n,pin):
    raw=sp.check_output(['git','--no-replace-objects','-C',str(repo),'show','HEAD:'+n],timeout=120);p=repo/n;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==pin and p.read_bytes()==raw,'exact closure source '+n);return raw
def module(repo,n,pin):
    m=types.ModuleType('epub16_prequit_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n,pin),m.__file__,'exec'),m.__dict__);return m
def once(s,a,b):need(s.count(a)==1,'exact closure anchor');return s.replace(a,b)
def transformed_test(repo):
    boot=module(repo,BOOT,BOOT_SHA);t=boot.module(repo,boot.TARGET);raw=t.transform_test(repo);need(sha(raw)==t.TEST_POST,'exact original target XCTest');s=raw.decode()
    anchor='            while !FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) {\n';s=once(s,anchor,WITNESS_SWIFT+anchor)
    timeout='                if ProcessInfo.processInfo.systemUptime > limit { throw NSError(domain: "D09Recorder", code: 1) }\n'
    s=once(s,timeout,timeout+WITNESS_LOOP)
    close='''                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
        }
        XCUIDevice.shared.orientation'''
    s=once(s,close,'''                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
            if clip == "01-epub16-return", phase == "end", !witnessed {
                throw NSError(domain: "D09PrequitWitness", code: 3)
            }
        }
        XCUIDevice.shared.orientation''')
    return s.encode()
def clip_source(repo):
    raw=exact(repo,BOUNDARY,BOUNDARY_SHA).decode();nodes=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=='clip'];need(len(nodes)==1,'exact clip function');s=ast.get_source_segment(raw,nodes[0]);s=once(s,"                audit.write('before-begin');d=screenshot(io,screen,PRE,root,phone['pixels'],proc,test);audit.write('before-end',file=PRE,**d)\n",'')
    s=once(s,"                audit.write('after-begin');d=screenshot(io,screen,POST,root,phone['pixels'],proc,test);audit.write('after-end',file=POST,**d)","                audit.write('after-begin');d=witness(root,uid,screen,end,phone['pixels'],proc,test);audit.write('after-end',file=POST,**d)")
    return s.encode()
def shell_source(repo):
    boot=module(repo,BOOT,BOOT_SHA);raw=boot.run_source(repo);need(sha(raw)==OLD_RUNNER,'exact prior boot runner');s=raw.decode()
    for mode,tail in (('prepare',''),('record',' "$1"')):s=once(s,'python3 -I -B ci/epub-targeted-resume-draft/target.py '+mode+tail,'python3 -I -B '+FOLDER+'/closure.py '+mode+tail)
    return s.encode()
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,'duplicate witness key');d[k]=v
    return d
def obj(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite witness')))
def reply(raw,nonce,bytes_count):
    x=obj(raw);need(type(x) is dict and set(x)=={'nonce','began','captured','uptimeBegan','uptimeCaptured','bytes','screenCount'} and x['nonce']==nonce and str(uuid.UUID(nonce)).upper()==nonce and type(x['bytes']) is int and x['bytes']==bytes_count and type(x['screenCount']) is int and x['screenCount']==1,'exact witness nonce/size')
    for n in ('began','captured','uptimeBegan','uptimeCaptured'):need(type(x[n]) in (int,float) and math.isfinite(x[n]) and x[n]>0,'valid witness clocks')
    need(0<=x['captured']-x['began']<=7 and 0<=x['uptimeCaptured']-x['uptimeBegan']<=7 and abs((x['captured']-x['began'])-(x['uptimeCaptured']-x['uptimeBegan']))<.5,'bounded witness clock agreement');return x
# Keep the path predicate separate, allowing actual application and marker UUIDs.
def runner_path(end,uid):
    p=Path(end).parent;parts=p.parts
    need(Path(end).resolve()==Path(end) and Path(end).name==STEM+'.end' and p.resolve()==p and p.is_dir() and len(parts)>=9,'exact owned runner path')
    need(parts[-9:-3]==('Devices',uid,'data','Containers','Data','Application') and parts[-2]=='Documents' and parts[-1].startswith('phone-layout-'),'same owned runner Documents path')
    for u in (parts[-3],parts[-1].removeprefix('phone-layout-')):need(str(uuid.UUID(u)).upper()==u.upper(),'exact runner UUID')
    return p

def stable_read(p,limit):
    need(p.resolve()==p,'linked witness source');fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.geteuid() and 0<a.st_size<=limit,'unsafe witness source');raw=f.read(limit+1);b=os.fstat(fd)
    c=p.lstat();sig=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink,s.st_mode)
    need(len(raw)==a.st_size and sig(a)==sig(b)==sig(c),'witness changed');return raw

def exclusive(p,b):
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
def witness(boundary,root,uid,screen,end,pixels,proc,test):
    boundary.private(root);boundary.identity(uid,screen);parent=runner_path(end,uid);paths={k:parent/(end.name+'.witness-'+k) for k in ('request','png','done')};ack=parent/(end.name+'.ack')
    need(proc.poll() is None and test.poll() is None and not any(os.path.lexists(p) for p in (*paths.values(),ack,root/POST,root/REPLY)),'fresh active witness')
    nonce=str(uuid.uuid4()).upper();began=time.time();deadline=time.monotonic()+7;exclusive(paths['request'],nonce.encode())
    while not os.path.lexists(paths['done']):
        need(proc.poll() is None and test.poll() is None and time.monotonic()<deadline and not os.path.lexists(ack),'prequit witness unavailable');time.sleep(.05)
    need(proc.poll() is None and test.poll() is None and time.monotonic()<deadline and not os.path.lexists(ack),'prequit witness late/interrupted');raw=stable_read(paths['done'],4096);png=stable_read(paths['png'],LIMIT);r=reply(raw,nonce,len(png));need(began<=r['began']<=r['captured']<=time.time(),'witness outside request window')
    exclusive(root/POST,png);exclusive(root/REPLY,raw);desc=boundary.png(root,POST,pixels);need(desc['bytes']==len(png) and desc['sha256']==sha(png) and proc.poll() is None and test.poll() is None and time.monotonic()<deadline,'witness changed/late before stop')
    return dict(**desc,nonce=nonce,replySHA256=sha(raw),requestEpoch=began)

def derived(repo):
    b=module(repo,BOUNDARY,BOUNDARY_SHA);raw=clip_source(repo);need(sha(raw)==NEW_CLIP,'exact derived clip');b.PHASES=PHASES;b.AUDIT=AUDIT;b.POST=POST;b.witness=lambda *args:witness(b,*args);exec(compile(raw,str(repo/BOUNDARY),'exec'),b.__dict__);return b

def prepare(repo):
    boot=module(repo,BOOT,BOOT_SHA);t=boot.module(repo,boot.TARGET);t.prepare(repo);p=repo/'DuoReaderUITests/EPUBRootTests.swift';need(sha(p.read_bytes())==t.TEST_POST,'exact original prepared XCTest');raw=transformed_test(repo);need(sha(raw)==NEW_TEST,'exact new witness XCTest');p.write_bytes(raw)
def record(repo,bundle):
    boot=module(repo,BOOT,BOOT_SHA);boot.context(repo);t=boot.module(repo,boot.TARGET);need(sha(transformed_test(repo))==NEW_TEST,'exact witness transformation');t.TEST_POST=NEW_TEST;b=derived(repo);sys.path.insert(0,str(repo/'ci'))
    import record_phone_layout as phone,record_shelf76 as rec
    need(sha((repo/'ci/record_shelf76.py').read_bytes())==t.RECORDER_POST and phone.clip is rec.clip,'exact original prepared recorder')
    old=phone.clip;phone.clip=lambda *args:b.clip(rec,*args)
    try:t.record(repo,bundle)
    finally:phone.clip=old;sys.path.pop(0)

def verify(repo,out):
    b=derived(repo);root=Path(out).resolve();b.private(root);phone=obj(stable_read(root/'phone.json',4096));uid=phone['udid'];screen=phone['display'];b.identity(uid,screen);need(phone['pixels']==[1206,2622] and phone['case']==CASE,'exact witness phone')
    raw=stable_read(root/AUDIT,32<<10);rows=[obj(x) for x in raw.splitlines()];need(b''.join(b.canonical(x)+b'\n' for x in rows)==raw and [x['phase'] for x in rows]==list(PHASES),'exact witness sequence');a={}
    for x in rows:
        phase=x['phase'];extra={'file','bytes','sha256','nonce','replySHA256','requestEpoch'} if phase=='after-end' else {'code'} if phase=='exit' else set();need(set(x)=={'phase','uid','display','epoch','monotonic_ns'}|extra and x['uid']==uid and x['display']==screen and type(x['epoch']) in (int,float) and math.isfinite(x['epoch']) and x['epoch']>0 and type(x['monotonic_ns']) is int and x['monotonic_ns']>=0,'exact witness row');a[phase]=x
    need(all(x['epoch']<=y['epoch'] and x['monotonic_ns']<y['monotonic_ns'] and abs((y['epoch']-x['epoch'])-(y['monotonic_ns']-x['monotonic_ns'])/1e9)<.5 for x,y in zip(rows,rows[1:])),'witness host clock order');need(type(a['exit']['code']) is int and a['exit']['code']==0,'normal recorder exit')
    for x,y,limit in (('spawn','ready',34),('after-begin','after-end',8),('sigint','exit',41),('exit','owned-group-absent',3.5)):need((a[y]['monotonic_ns']-a[x]['monotonic_ns'])/1e9<=limit,'bounded witness phase')
    end=a['after-end'];desc=b.png(root,POST,phone['pixels']);raw=stable_read(root/REPLY,4096);r=reply(raw,end['nonce'],desc['bytes']);need(end['file']==POST and {k:end[k] for k in ('bytes','sha256')}==desc and end['replySHA256']==sha(raw) and type(end['requestEpoch']) in (int,float) and math.isfinite(end['requestEpoch']) and a['after-begin']['epoch']<=end['requestEpoch']<=r['began']<=r['captured']<=end['epoch'],'exact witness binding')
    clips=[obj(x) for x in stable_read(root/'clips.jsonl',128<<10).splitlines()];need([x['phase'] for x in clips]==['request','ready','released','result','stop','original'] and all(x['clip']==STEM for x in clips),'exact old handshake');c={x['phase']:x['epoch'] for x in clips};e={n:x['epoch'] for n,x in a.items()};need(c['request']<=e['spawn']<=c['ready']<=e['ready']<=e['release-before']<=c['released']<=e['release-after']<=c['result']<=e['result']<=e['after-begin']<=e['after-end']<=e['sigint']<=e['exit']<=e['owned-group-absent']<=c['stop']<=c['original'],'original handshake witness binding')

def disposable(repo):
    boot=module(repo,BOOT,BOOT_SHA);boot.context(repo);t=boot.module(repo,boot.TARGET);t.pin_clean(repo);need(not boot.git(repo,'status','--short','--untracked-files=all') and not os.path.lexists(repo/'citation-proof'),'exact clean disposable');raw=shell_source(repo);need(sha(raw)==NEW_RUNNER,'exact witness shell')
    old=os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix='epub16-prequit-') as d:
            top=Path(d).resolve();p=top/'run.sh';p.write_bytes(raw);bound=top/'bound';bound.mkdir(mode=0o700);h=t.helper(repo);sp.run(['bash',str(p),'--resume-hevc'],cwd=repo,env=dict(os.environ,**{h.ENV:str(bound)}),check=True)
        out=repo/'citation-proof';row=t.cleanup(repo);phone=obj(stable_read(out/'phone.json',4096));need(phone['udid']==row['udid'],'same cleaned phone');boot.verify_boot(stable_read(out/'run.log',8<<20),phone['udid']);verify(repo,out)
    finally:os.umask(old)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','record','run-disposable'));p.add_argument('bundle',nargs='?');a=p.parse_args();repo=Path.cwd().resolve()
    if a.mode=='record':need(a.bundle is not None,'exact test plan');record(repo,a.bundle)
    else:need(a.bundle is None,'unexpected plan');{'prepare':prepare,'run-disposable':disposable}[a.mode](repo)
