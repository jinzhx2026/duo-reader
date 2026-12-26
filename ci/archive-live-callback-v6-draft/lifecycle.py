"""Dormant real D10 private native lifecycle. No CLI, workflow or receipt emission."""
import hashlib,io,json,os,platform,re,signal,stat,subprocess as sp,tarfile,time,types,uuid
from pathlib import Path
BASE='e3f0872bf09d988410641219b8a4d01973b7eb23'
TREES={'DuoReader':'8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77','Config':'31635d163fc451855eac1e77326705614c9f8878','Share':'61fabad13dfece066b15583141b9cd2165f5cc26','DuoReaderUITests':'94ea71ebeeb7c80da0c5053796b2222889d59a48','project.yml':'47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94'}
GENERATED='ci/archive-live-generated-v5-draft/generated.py'
GENERATED_PATHS={'Config/Reader.plist','Config/Share.plist'}
CALLBACK_STREAM='ci/archive-live-callback-v6-draft/callback_stream.py'
PINS={CALLBACK_STREAM:'57a675d3a7ca0d2ab009f261acf332f4d613d8bec67fc8a9ae9c2ebd135b15c1',GENERATED:'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802','ci/modular-compile-final-audit-draft/audit.py':'17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927','ci/modular-compile-gate-draft/gate.py':'032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4','ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699','ci/archive-live-host-draft/original.py':'3671d6125f601c0ec24692c52eb394c399d7bfe3d9f860626ef273fca291cec6','ci/archive-live-native-draft/prepare_ui.py':'365e17da14beb57229fa9cdb301c70872730e11990fed9c444b5200ed6a4426a','ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7'}
CASE='DuoReaderUITests/ArchiveLiveRestoreTests/testArchiveRecoverRealTXT'
SIM=['xcrun','simctl']
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return sp.check_output(['git','-C',str(repo),*args],timeout=120)
def command(args,timeout=60):return sp.check_output(args,text=True,stderr=sp.STDOUT,timeout=timeout).strip()
def module(repo,name):
    p=repo/name;need(p.resolve()==p and p.is_file(),'unsafe source');raw=p.read_bytes();need(sha(raw)==PINS[name],'source pin drift')
    m=types.ModuleType('archive_lifecycle_'+p.stem);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m

def prepare(repo,build):
    repo=Path(repo).resolve();build=Path(build).resolve();need(not build.exists() and not build.is_relative_to(repo) and not repo.is_relative_to(build),'fresh disjoint build')
    commit=git(repo,'rev-parse','HEAD').decode().strip();need(git(repo,'merge-base','--is-ancestor',BASE,commit)==b'','reviewed lineage required')
    for p,d in TREES.items():need(git(repo,'rev-parse',commit+':'+p).decode().strip()==d,'formal tree drift '+p)
    need(not git(repo,'status','--porcelain','--',*TREES),'dirty formal source')
    ui=module(repo,'ci/archive-live-native-draft/prepare_ui.py');h=module(repo,'ci/archive-live-host-draft/host.py');h.contract(repo)
    for p,d in PINS.items():need(sha((repo/p).read_bytes())==d,'support drift')
    rendered=ui.render(repo);raw=git(repo,'archive','--format=tar',commit,*TREES);rows={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as t:
        for item in t:
            p=Path(item.name);need(not p.is_absolute() and '..' not in p.parts and p.parts[0] in TREES,'archive escaped')
            if item.isdir():continue
            need(item.isfile() and item.name not in rows,'unsafe archive entry');rows[item.name]=t.extractfile(item).read()
    build.mkdir(mode=0o700)
    for p,b in rows.items():
        f=build/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    # Exact archive-only patches; apply outside source repository using no-index.
    for p in ('ci/archive-transaction-draft/archive-transaction.patch','ci/archive-transaction-followup-draft/archive-recovery-followup.patch'):
        ui.pinned(repo,p)
        sp.run(['git','apply','--check',str(repo/p)],cwd=build,check=True,timeout=30)
        sp.run(['git','apply',str(repo/p)],cwd=build,check=True,timeout=30)
    patched={str(f.relative_to(build)):f.read_bytes() for f in build.rglob('*') if f.is_file()}
    need(set(rows)<=set(patched),'patch deleted source')
    delta={p for p,b in patched.items() if rows.get(p)!=b}
    need(delta==set(ui.PRODUCT_POST) and all(sha(patched[p])==d for p,d in ui.PRODUCT_POST.items()),'archive-only exact patch scope')
    for p,b in rendered.items():
        target=build/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
    final={str(f.relative_to(build)):sha(f.read_bytes()) for f in build.rglob('*') if f.is_file()}
    manifest=dict(sourceCommit=commit,trees=TREES,case=CASE,sourceSHA256=final,archivePatchPostimages=ui.PRODUCT_POST,diagnosticPostimages=ui.RENDER_POST)
    check_manifest(build,manifest);return manifest

def scope_mismatch(label,got,want):
    if got==want:return
    # Relative names only; bounded diagnostic (also retained in private build log).
    def brief(values):
        rows=sorted(values)
        return repr(rows[:8])[:320]+(" total="+str(len(rows)) if rows else "")
    raise ValueError(label+" unexpected="+brief(got-want)+" missing="+brief(want-got))

def check_manifest(build,m,generated=False):
    rows=m['sourceSHA256'];need(m['case']==CASE and m['trees']==TREES,'manifest identity')
    need(type(generated) is bool,'invalid generated scope stage')
    extra=GENERATED_PATHS if generated else set()
    need(not set(rows)&GENERATED_PATHS,'prepared manifest already contains generated plist')
    for name,d in rows.items():
        p=build/name
        need(p.resolve()==p and p.is_file(),'prepared source drift '+name)
        st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and sha(p.read_bytes())==d,'prepared source drift '+name)
    scope_mismatch('unexpected donor source',{f.name for f in (build/'Donor').iterdir() if not f.is_dir() or f.is_symlink()},{'Courier.swift','project.yml'})
    for name in ('DuoReader','DuoReaderUITests','Config','Share'):
        root=build/name;need(root.is_dir() and root.resolve()==root,'unexpected formal directory '+name)
        expected={n for n in set(rows)|extra if n.startswith(name+'/')}
        expected_dirs={str(part) for n in expected for part in Path(n).parents if str(part).startswith(name+'/')}
        got={str(f.relative_to(build)) for f in root.rglob('*') if not f.is_dir() or f.is_symlink()}
        dirs={str(f.relative_to(build)) for f in root.rglob('*') if f.is_dir() and not f.is_symlink()}
        scope_mismatch('unexpected formal input '+name,got,expected)
        scope_mismatch('unexpected formal directory '+name,dirs,expected_dirs)

def check_generated_manifest(repo,build,manifest,name,source_sha,created,prior=None):
    # Only exact known two paths reach this separate stage; semantic/raw/PBX
    # verification is compulsory before either build and after both.
    check_manifest(build,manifest,generated=True)
    g=module(repo,GENERATED)
    return g.capture(repo,build,name,source_sha,created,prior)

def build_commands(build,udid):
    need(str(uuid.UUID(udid)).upper()==udid,'canonical device UUID')
    args=['-destination','platform=iOS Simulator,id='+udid,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
    return [(build/'Donor',['xcodegen','generate']),(build,['xcodegen','generate']),
      (build/'Donor',['xcodebuild','build','-quiet','-project','OrbitCourier.xcodeproj','-scheme','OrbitCourier','-derivedDataPath','donor-build',*args]),
      (build,['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build',*args])]

def artifacts(repo,build,h):
    # Exact generic vetted xctestrun validator adapted only one actual donor path.
    p=module(repo,'ci/knowledge-two-files-lifecycle-draft/prepare_build.py')
    product=build/'build/Build/Products';debug=product/'Debug-iphonesimulator'
    paths={h.BUNDLE:debug/'DuoReader.app',h.RUNNER:debug/'DuoReaderUITests-Runner.app',h.DONOR:build/'Donor/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app'}
    exes={b:p.bundle_executable(path,b,build) for b,path in paths.items()}
    import plistlib
    plans=list(product.glob('*.xctestrun'));need(len(plans)==1 and plans[0].name=='DuoReader_iphonesimulator27.3-arm64.xctestrun' and plans[0].resolve()==plans[0],'wrong native test plan')
    plan=plans[0];obj=plistlib.loads(plan.read_bytes())
    if 'TestConfigurations' in obj:
        configs=[c for c in obj['TestConfigurations'] if c.get('IsEnabled',True)];need(len(configs)==1,'ambiguous configurations');targets=configs[0]['TestTargets']
    else:targets=[v for k,v in obj.items() if not k.startswith('__') and isinstance(v,dict)]
    need(len(targets)==1,'ambiguous test target');t=targets[0]
    def expand(v):
        need(type(v) is str and v,'missing test path');path=Path(v.replace('__TESTROOT__',str(product)).replace('__TESTHOST__',str(paths[h.RUNNER])))
        need(path.is_absolute() and path.resolve()==path and path.is_relative_to(product),'escaped test path');return path
    need(expand(t.get('TestHostPath')) in (paths[h.RUNNER],exes[h.RUNNER]) and expand(t.get('UITargetAppPath'))==paths[h.BUNDLE],'wrong host/target')
    plugin=paths[h.RUNNER]/'PlugIns/DuoReaderUITests.xctest';need(expand(t.get('TestBundlePath'))==plugin,'wrong plugin')
    for k in ('CommandLineArguments','UITargetAppCommandLineArguments'):need(t.get(k) in (None,[]),'unexpected launch arguments')
    exe=p.bundle_executable(plugin,h.BUNDLE+'.uitests',build)
    return paths,exes,plan,exe,{b:sha(f.read_bytes()) for b,f in exes.items()},sha(exe.read_bytes()),sha(plan.read_bytes())

def panel(mapping):
    parts=re.split(r'(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$',mapping)
    found=[(n,s.strip(),b) for n,s,b in zip(parts[1::3],parts[2::3],parts[3::3]) if re.search(r'(?m)^\s*Screen Type:\s*Integrated\s*$',b)]
    need(len(found)==1,'one integrated LCD required');n,s,b=found[0]
    need(re.fullmatch(r'LCD(?:-\d+)?',s) and re.search(r'(?m)^\s*Screen ID:\s*'+n+r'\s*$',b) and re.search(r'Pixel Size:\s*\{1206,\s*2622\}',b),'native LCD geometry')
    return n

def test_command(plan,udid,out):
    return ['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+udid,'-parallel-testing-enabled','NO','-resultBundlePath',str(out/'Phone.xcresult'),'-only-testing:'+CASE]
def summary_ok(o):
    return o.get('result')=='Passed' and all(type(o.get(k)) is int and o[k]==v for k,v in (('totalTestCount',1),('passedTests',1),('failedTests',0))) and type(o.get('skippedTests',0)) is int and o.get('skippedTests',0)==0

def stop(proc,interrupt=False):
    if proc.poll() is None:
        try:os.killpg(proc.pid,signal.SIGINT if interrupt else signal.SIGTERM)
        except ProcessLookupError:pass
        try:proc.wait(timeout=40 if interrupt else 15)
        except sp.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=15)
    return proc.returncode

def active_log(path):
    # Readiness log is actively written, unlike immutable evidence. Bound and
    # reject unsafe path; a growing file cannot satisfy stable-read checks.
    import stat
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=1<<20,'unsafe active recorder log')
        raw=f.read((1<<20)+1);need(len(raw)<=1<<20,'active log bound');return raw

def diagnostic(repo,build,out):
    """Explicit future Mac call; actual native diagnostic only, no pass receipt."""
    repo,build,out=map(lambda p:Path(p).resolve(),(repo,build,out));need(platform.system()=='Darwin' and platform.machine()=='arm64','Apple Silicon Mac only')
    need(not out.exists() and all(not out.is_relative_to(p) and not p.is_relative_to(out) for p in (repo,build)),'private disjoint output')
    need(command(['xcodebuild','-version'])=='Xcode 27.3\nBuild version 27C47' and command(['xcrun','--sdk','iphonesimulator','--show-sdk-version'])=='27.3','toolchain drift')
    h=module(repo,'ci/archive-live-host-draft/host.py');lease=h.DeviceLease();out.mkdir(mode=0o700);test=record=collector=None;events=[];success=False
    def event(kind,**kw):events.append(dict(event=kind,epoch=time.time(),**kw))
    def save(name,value):h.store(out,out/name,h.canonical(value),2<<20)
    try:
        manifest=prepare(repo,build);save('source-manifest.json',manifest)
        u=lease.create();event('created',udid=u,name=lease.name)
        check_manifest(build,manifest)
        raw_manifest=h.read(out,out/'source-manifest.json',2<<20)
        need(raw_manifest==h.canonical(manifest),'actual prepared manifest changed')
        source_sha=sha(raw_manifest);before=None
        with (out/'build.log').open('xb') as log:
            def generated_stage(name,prior=None):
                try:
                    raw,value=check_generated_manifest(repo,build,manifest,name,source_sha,events[0],prior)
                    need(h.read(out,out/'source-manifest.json',2<<20)==raw_manifest,'actual prepared manifest changed during audit')
                    h.store(out,out/name,raw,2<<20)
                    for path in sorted(value['plists']):
                        log.write(('GENERATED_PLIST '+name+' '+path+' '+value['plists'][path]['sha256']+'\n').encode())
                    log.flush();return value
                except Exception as exc:
                    log.write(('GENERATED_SCOPE_FAIL '+name+' '+str(exc)[:1024]+'\n').encode('utf-8','backslashreplace'));log.flush();raise
            for index,(cwd,args) in enumerate(build_commands(build,u)):
                sp.run(args,cwd=cwd,stdout=log,stderr=sp.STDOUT,check=True,timeout=720)
                if index==1:before=generated_stage('generated-before.json')
                if index==3:
                    need(before is not None,'missing post-generation audit')
                    generated_stage('generated-after.json',before)
        paths,exes,plan,plugin,binaries,plugin_sha,plan_sha=artifacts(repo,build,h)
        for p in (*exes.values(),plugin):need(command(['xcrun','lipo','-archs',str(p)])=='arm64','binary architecture')
        save('binary-pins.json',dict(apps=binaries,pluginSHA256=plugin_sha,planSHA256=plan_sha))
        need(h.own_row(h.inventory(),lease.name,u)['state']=='Shutdown','fresh device state')
        command([*SIM,'boot',u],90);command([*SIM,'bootstatus',u,'-b'],240)
        row=h.own_row(h.inventory(),lease.name,u);need(row['state']=='Booted' and row.get('isAvailable') is True,'boot confirmation')
        inventory=command([*SIM,'listapps',u]);need(all(b not in inventory for b in binaries),'fresh device contains app')
        for b in (h.DONOR,h.BUNDLE):command([*SIM,'install',u,str(paths[b])],120)
        native=h.native_class(repo)(lease,time.time(),binaries,plugin_sha)
        stream=module(repo,CALLBACK_STREAM);collector=stream.LiveCallbacks(native,out);collector.start()
        native.callbacks=collector.callbacks;native.preflight()
        mapping=command([*SIM,'io',u,'enumerate']);display=panel(mapping);h.store(out,out/'displays.txt',mapping.encode(),64<<10)
        save('phone.json',dict(udid=u,name=lease.name,case=CASE,model='iPhone18,3',ios='27.3',display=display,pixels=[1206,2622]))
        movie=out/'01-archive.mp4'
        with (out/'record.log').open('xb') as log:record=sp.Popen([*SIM,'io',u,'recordVideo','--display='+display,'--codec=hevc',str(movie)],stdout=log,stderr=sp.STDOUT,start_new_session=True,env=dict(os.environ,NSUnbufferedIO='YES'))
        event('record-request',pid=record.pid,display=display,codec='hevc');end=time.monotonic()+35
        while b'Recording started' not in active_log(out/'record.log'):
            need(record.poll() is None and time.monotonic()<end,'recording not ready');time.sleep(.1)
        event('record-ready');time.sleep(.8);need(artifacts(repo,build,h)[4:]==(binaries,plugin_sha,plan_sha),'binary/plan changed')
        with (out/'xctest.log').open('xb') as log:test=sp.Popen(test_command(plan,u,out),cwd=build,stdout=log,stderr=sp.STDOUT,start_new_session=True)
        event('test-start',pid=test.pid,case=CASE)
        host=h.Host(repo,out,native,test,record,time.monotonic()+1800)
        prior_guard=host.guard
        def guarded(final=False):
            prior_guard(final);collector.guard()
        host.guard=guarded
        res=host.run(timeout=300)
        need(host.evidence.count==5 and record.poll() is None,'checkpoint/recorder incomplete')
        need(test.wait(timeout=150)==0 and record.poll() is None,'test/recorder failure');event('test-exit',status=0)
        collector.finish(host.callbacks);collector=None
        time.sleep(.8);need(panel(command([*SIM,'io',u,'enumerate']))==display and record.poll() is None,'display or recorder drift')
        need(stop(record,True)==0,'recorder stop failed');record=None
        # Read exact real original digest, reuse pinned original implementation.
        fd=os.open(movie,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        import stat
        with os.fdopen(fd,'rb') as f:
            a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=1<<30,'unsafe original');d=hashlib.sha256();n=0
            for b in iter(lambda:f.read(1<<20),b''):d.update(b);n+=len(b)
            z=os.fstat(f.fileno());need(n==a.st_size==z.st_size and (a.st_ino,a.st_ctime_ns,a.st_mtime_ns)==(z.st_ino,z.st_ctime_ns,z.st_mtime_ns),'original changed')
        event('record-stop',original=dict(sha256=d.hexdigest(),size=n))
        summary=json.loads(command(['xcrun','xcresulttool','get','test-results','summary','--path',str(out/'Phone.xcresult')],60));save('native-summary.json',summary);need(summary_ok(summary),'not one passed test')
        replay=h.replay(repo,out,udid=u,name=lease.name,binaries=binaries,plugin_sha=plugin_sha);need(replay['checkpoints']==5 and res['checkpoints']==5,'state replay incomplete')
        window={e['event']:e['epoch'] for e in events}
        times=replay['checkpointEpochs'];need(set(times)==set(h.STAGES) and all(window['test-start']-2<=t<=capture<=observed<=window['test-exit']+2 for t,capture,observed in times.values()),'checkpoint/test epoch binding')
        event('state-replay',checkpoints=5,checkpointEpochs=times,scope='read-only-state-only');success=True
    finally:
        try:
            try:
                if test is not None and test.poll() is None:stop(test)
            finally:
                try:
                    if record is not None and record.poll() is None:stop(record,True)
                finally:
                    if collector is not None:collector.terminate()
        finally:
            try:clean=lease.cleanup()
            except BaseException as exc:
                save('cleanup.json',dict(cleanupConfirmed=False,name=lease.name,udid=lease.udid,error=type(exc).__name__));raise
            else:save('cleanup.json',dict(clean,name=lease.name))
            finally:save('lifecycle.json',dict(case=CASE,events=events,diagnosticCompleted=success,acceptance='not-evaluated',name=lease.name,udid=lease.udid))
