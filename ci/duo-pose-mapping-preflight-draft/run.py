"""Source-only draft, actual native execution only under separate approval."""
import argparse, hashlib, importlib.util, json, math, os, platform, re, stat, subprocess as sp, sys, time
from pathlib import Path

ROOT=Path.cwd(); DIR=Path(__file__).resolve().parent
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
SDK=['Xcode 27.3','Build version 27C47','27.3']
DEV='/Applications/Xcode_27.3.app/Contents/Developer'
SIM=['xcrun','simctl']; RT='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
KIND='com.apple.CoreSimulator.SimDeviceType.iPhone-Duo'; NAME='DuoNativePoseMapping'
CASE='DuoReaderUITests/DuoPoseMappingUITests/testNativePoseMapping'
PHASES=('closed-before','opened','closed-after')
SOURCE_SHA='24ecea098ce93e88b1f6470f7e531e941fa169cdf35f9f6bdf087c5ff603bad2'
PINS={'project.yml':'2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82',
'DuoReaderUITests/ShelfAtlasTests.swift':'39e5ac02b06f3513da448332e23dc23e0664e34834023a986efb5a3799acf6d6',
'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',
'ci/duo-devicectl-cap-probe-draft/probe.py':'c70e70dcb4bdb7a7d79af56cf79ebb4ef83625ac4c73b1855c8966572e475e89',
'ci/record_shelf76.py':'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c'}
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(p,limit=1<<20):
    s=p.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=limit,'invalid bounded regular source/marker')
    return p.read_bytes()
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def check():
    need(not sp.check_output(['git','--no-replace-objects','diff','--name-only',BASE,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'],timeout=30),'formal scope drift')
    for p,h in PINS.items():need(sha(regular(ROOT/p))==h,'pinned source drift: '+p)
    need(sha(regular(DIR/'DuoPoseMappingUITests.swift'))==SOURCE_SHA,'fixture drift')
    need(not os.path.lexists(ROOT/'DuoReaderUITests/DuoPoseMappingUITests.swift'),'fixture already present')
    print('DUO_NATIVE_POSE_MAPPING_SOURCE_ONLY_OK')
def parse(raw,v2):
    return json.loads(raw,object_pairs_hook=v2.pairs,parse_constant=v2.reject_constant)
def num(n):
    need(type(n) in (float,int) and math.isfinite(n),'nonfinite/invalid marker');return float(n)
def stable(rows,open_):
    need(type(rows) is list and len(rows)==2,'two genuine stable rows required')
    times=[]
    for row in rows:
        need(type(row) is dict and set(row)=={'epoch','radians','width','height'},'wrong marker keys')
        n,w,h=num(row['radians']),num(row['width']),num(row['height'])
        need(abs(n-(math.pi if open_ else 0))<=.05,'wrong native hinge')
        need((abs(min(w,h)-669)<=2 and abs(max(w,h)-951)<=2) if open_ else (abs(w-466)<=2 and abs(h-678)<=2),'wrong native AX frame')
        times.append(num(row['epoch']))
    need(times[0]<times[1],'nonordered settled observations');return times
def request(row,phase,not_before):
    need(type(row) is dict and set(row)=={'phase','requestEpoch','fromRadians','toRadians','pre'} and row['phase']==phase,'wrong request')
    o=phase=='opened';fr=math.pi if phase=='closed-after' else 0
    need(abs(num(row['fromRadians'])-fr)<=.05 and abs(num(row['toRadians'])-(math.pi if o else 0))<=.05,'wrong requested angle')
    t=stable(row['pre'],o);need(not_before<=num(row['requestEpoch'])<=t[0]<t[1],'wrong request chronology');return t
def ended(row,phase,ack):
    need(type(row) is dict and set(row)=={'phase','post'} and row['phase']==phase,'wrong end')
    t=stable(row['post'],phase=='opened');need(ack<=t[0]<t[1],'post-ACK chronology');return t
def maps(raw,phase,rec):
    parts=re.split(r'(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$',raw)
    labels=[l.strip() for l in parts[2::3]];result={}
    for name in ('LCD','LCD-1'):
        if name in labels:
            need(labels.count(name)==1,'duplicate panel')
            result[name]=rec.display(raw,name)
    need(len(set(result.values()))==len(result),'colliding panel IDs')
    need(('LCD-1' if phase=='opened' else 'LCD') in result,'actual active-pose panel missing')
    return result
def wait_marker(proc,base,glob,since,deadline,logpath=None):
    while time.monotonic()<deadline:
        if logpath is not None:need(logpath.stat().st_size<=16<<20,'native diagnostic log exceeded bound')
        hits=[]
        for p in base.glob(glob):
            s=p.lstat()
            if s.st_mtime>=since:
                need(stat.S_ISREG(s.st_mode) and not p.parent.is_symlink(),'unsafe marker path');hits.append(p)
        need(len(hits)<=1,'ambiguous active test marker')
        if hits:return hits[0]
        need(proc.poll() is None,'native test exited before marker');time.sleep(.1)
    raise TimeoutError('native marker deadline')
def inventory(text,v2):
    obj=parse(text,v2);need(type(obj) is dict and type(obj.get('devices')) is dict and RT in obj['devices'],'complete runtime inventory')
    rows={}
    for runtime,values in obj['devices'].items():
        need(type(runtime) is str and type(values) is list,'bad runtime shape')
        for row in values:
            u=v2.identity(row['udid']);need(u not in rows and row.get('state') in v2.STATES and type(row.get('name')) is str,'bad or duplicate inventory row');rows[u]=(runtime,row)
    return rows
def exact_case(tree):
    leaves=[]
    def walk(node,bundle=False,depth=0):
        need(type(node) is dict and depth<12,'invalid XCTest tree')
        bundle=bundle or (node.get('nodeType')=='UI test bundle' and node.get('name')=='DuoReaderUITests')
        if node.get('nodeType')=='Test Case':leaves.append((bundle,node.get('nodeIdentifier'),node.get('result')))
        children=node.get('children',[]);need(type(children) is list and len(children)<100,'invalid test children')
        for child in children:walk(child,bundle,depth+1)
    roots=tree.get('testNodes');need(type(roots) is list and 0<len(roots)<10,'invalid test roots')
    for root in roots:walk(root)
    need(len(leaves)==1 and leaves[0][0] and leaves[0][1] in (CASE.split('/',1)[1],CASE.split('/',1)[1]+'()') and leaves[0][2]=='Passed','wrong actual XCTest case')
def run():
    check();need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==DEV,'exact native host/toolchain required')
    v2=module('duo_pose_cleanup','ci/exact-uuid-cleanup-v2-draft/cleanup.py')
    rec=module('duo_pose_record_source','ci/record_shelf76.py')
    out=ROOT/'citation-proof';need(not os.path.lexists(out),'nonfresh diagnostic path');out.mkdir(mode=0o700)
    report={'kind':'duo-native-pose-mapping-preflight-v1','recordingAttempted':False,'productEvidence':False,'physicalDeviceEvidence':False,'sameCaseEvidence':False,'fullEvidencePass':False,'nativeHingeVerified':False,'mappingObserved':False,'deviceCreated':False,'cleanupConfirmed':None,'rows':[]}
    fresh=None; creation=False; test=None
    with (out/'run.log').open('x') as log:
        def emit(obj):print(json.dumps(obj,sort_keys=True),file=log,flush=True)
        def cmd(label,args,timeout):
            p=v2.bounded_run(args,timeout=timeout,check=False,capture_output=True,text=True)
            a,b=v2.decode(p.stdout),v2.decode(p.stderr);emit({'label':label,'argv':args,'code':p.returncode,'stdout':a,'stderr':b});need(p.returncode==0,label+' failed');return a
        def jsoncmd(label,args,timeout):return parse(cmd(label,args,timeout),v2)
        try:
            lines=cmd('xcode',['xcodebuild','-version'],20).strip().splitlines()+cmd('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-version'],20).strip().splitlines()
            (out/'toolchain.txt').write_text('\n'.join(lines)+'\n');need(lines==SDK,'exact SDK/build required')
            runtime=jsoncmd('runtimes',SIM+['list','runtimes','-j'],45)['runtimes']
            hits=[r for r in runtime if r.get('identifier')==RT];need(len(hits)==1 and hits[0].get('isAvailable') is True and hits[0].get('version')=='27.3' and hits[0].get('buildversion')=='24C64','native runtime unavailable')
            types=jsoncmd('types',SIM+['list','devicetypes','-j'],45)['devicetypes'];need(len([d for d in types if d.get('identifier')==KIND and d.get('name')=='iPhone Duo'])==1,'native Duo type unavailable')
            prior=inventory(cmd('before-create',SIM+['list','devices','-j'],45),v2)
            need(all(row.get('name')!=NAME for _,row in prior.values()),'dedicated name already exists')
            creation=True
            raw=cmd('create',SIM+['create',NAME,KIND,RT],45).strip();uid=v2.identity(raw)
            need(uid not in prior,'create returned preexisting UUID');fresh=uid.upper();report.update(deviceCreated=True,udid=fresh)
            cmd('boot',SIM+['boot',fresh],90);cmd('bootstatus',SIM+['bootstatus',fresh,'-b'],180)
            after=inventory(cmd('after-boot',SIM+['list','devices','-j'],45),v2);runtime,row=after[uid]
            need(runtime==RT and row.get('name')==NAME and row.get('isAvailable') is True and row.get('state')=='Booted' and row.get('deviceTypeIdentifier')==KIND,'fresh boot identity mismatch')
            need(cmd('model',SIM+['getenv',fresh,'SIMULATOR_MODEL_IDENTIFIER'],45).strip()=='iPhone19,4' and cmd('runtime-version',SIM+['getenv',fresh,'SIMULATOR_RUNTIME_VERSION'],45).strip()=='27.3','fresh boot model/version mismatch')
            data=Path(row['dataPath']);need(data.is_dir() and '/Devices/'+fresh+'/data' in str(data),'wrong simulator data path')
            need('com.jin.duoreader' not in cmd('fresh-apps',SIM+['listapps',fresh],45),'device already contains app')
            with (ROOT/'DuoReaderUITests/DuoPoseMappingUITests.swift').open('xb') as f:f.write(regular(DIR/'DuoPoseMappingUITests.swift'))
            need(not os.path.lexists(ROOT/'build') and not os.path.lexists(ROOT/'DuoReader.xcodeproj'),'stale build/project')
            cmd('xcodegen',['xcodegen','generate'],60)
            args=['-destination','platform=iOS Simulator,id='+fresh,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=','DUO_HINGE_FLAG=HAS_XCUI_HINGE']
            cmd('build',['xcodebuild','build-for-testing','-quiet','-scheme','DuoReader','-project','DuoReader.xcodeproj','-derivedDataPath','build',*args],900)
            plans=list((ROOT/'build/Build/Products').glob('DuoReader*.xctestrun'));need(len(plans)==1 and plans[0].is_file() and not plans[0].is_symlink(),'one exact fresh compiled plan')
            bundle=ROOT/'Pose.xcresult';need(not os.path.lexists(bundle),'stale result')
            command=['xcodebuild','test-without-building','-quiet','-xctestrun',str(plans[0]),'-destination','platform=iOS Simulator,id='+fresh,'-parallel-testing-enabled','NO','-resultBundlePath',str(bundle),'-only-testing:'+CASE]
            emit({'exactInvocation':command});since=time.time();test=sp.Popen(command,stdout=log,stderr=log);deadline=time.monotonic()+300
            root=data/'Containers/Data/Application';last=since;directory=None
            for phase in PHASES:
                if directory is None:
                    start=wait_marker(test,root,'*/Documents/duo-pose-*/'+phase+'.start.json',since,deadline,out/'run.log');directory=start.parent
                else:start=wait_marker(test,directory,phase+'.start.json',since,deadline,out/'run.log')
                r=parse(regular(start,8192),v2);times=request(r,phase,last);q0=time.time();need(times[-1]<=q0,'query before settled pose')
                raw=cmd('pose-'+phase,SIM+['io',fresh,'enumerate'],20);q1=time.time();m=maps(raw,phase,rec)
                acktime=time.time();need(q0<=q1<=acktime,'query clock order')
                ack=directory/(phase+'.ack.json')
                temp=directory/(phase+'.ack.tmp')
                with temp.open('x') as f:json.dump({'phase':phase,'epoch':acktime},f)
                need(not os.path.lexists(ack),'stale ACK');os.rename(temp,ack)
                end=wait_marker(test,directory,phase+'.end.json',since,deadline,out/'run.log');e=parse(regular(end,8192),v2);last=ended(e,phase,acktime)[-1]
                item={'phase':phase,'request':r,'queryStart':q0,'queryEnd':q1,'raw':raw,'ports':m,'ackEpoch':acktime,'end':e}
                report['rows'].append(item);emit({'pose':item})
            need(test.wait(timeout=max(1,min(30,deadline-time.monotonic())))==0,'native XCTest failed')
            summary=jsoncmd('summary',['xcrun','xcresulttool','get','test-results','summary','--path',str(bundle)],45)
            need(summary.get('result')=='Passed' and all(type(summary.get(k)) is int and summary[k]==v for k,v in [('totalTestCount',1),('passedTests',1),('failedTests',0),('skippedTests',0),('expectedFailures',0)]),'exact one successful native XCTest required')
            config=summary.get('devicesAndConfigurations');need(type(config) is list and len(config)==1,'ambiguous device summary')
            dev=config[0].get('device',{});need(v2.identity(dev.get('deviceId'))==uid and dev.get('deviceName')==NAME and dev.get('architecture')=='arm64' and dev.get('osBuildNumber')=='24C64' and dev.get('osVersion')=='27.3' and dev.get('platform')=='iOS Simulator' and dev.get('modelName') in ('iPhone','iPhone Duo'),'wrong test summary device')
            need(all(type(config[0].get(k)) is int and config[0][k]==v for k,v in [('passedTests',1),('failedTests',0),('skippedTests',0),('expectedFailures',0)]),'wrong device-specific test outcome')
            need(since<=num(summary['startTime'])<=num(report['rows'][0]['request']['requestEpoch'])<=last<=num(summary['finishTime'])<=time.time(),'actual XCTest time bracket')
            tree=jsoncmd('exact-tests',['xcrun','xcresulttool','get','test-results','tests','--path',str(bundle)],45)
            exact_case(tree)
            need((out/'run.log').stat().st_size<=16<<20,'native diagnostic log exceeded bound')
            ids=[row['ports'] for row in report['rows']]
            report.update(nativeHingeVerified=True,mappingObserved=True,closedBothBefore=set(ids[0])=={'LCD','LCD-1'},closedBothAfter=set(ids[2])=={'LCD','LCD-1'},portsConsistent=all(len({m[n] for m in ids if n in m})==1 for n in ('LCD','LCD-1')))
        except Exception as exc:report['blocker']=type(exc).__name__+': '+str(exc)[:500]
        finally:
            if test is not None and test.poll() is None:
                test.terminate()
                try:test.wait(timeout=10)
                except sp.TimeoutExpired:test.kill();test.wait(timeout=10)
            if fresh:
                try:
                    clean=v2.cleanup(fresh);report['cleanupReport']=clean;report['cleanupConfirmed']=clean['cleanupConfirmed'] is True
                except Exception:report['cleanupConfirmed']=False
            elif creation:report['cleanupConfirmed']=False
            emit({'diagnostic':report})
            (out/'checks.json').write_text(json.dumps(report,sort_keys=True)+'\n')
    # Intentional fail-only diagnostic; no product/recorded/native physical pass.
    return 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run'));a=p.parse_args();os.umask(0o077)
    if a.mode=='check':check()
    else:raise SystemExit(run())
