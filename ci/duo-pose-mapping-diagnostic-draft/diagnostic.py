"""Replay only an already authenticated, failed D09 Duo pose mapping diagnostic."""
import argparse, hashlib, importlib.util, json, math, re, stat, subprocess as sp
from pathlib import Path

ALLOWED={'checks.json','run.log','toolchain.txt'}
D09={'01-export.mp4','02-import.mp4','run.log','toolchain.txt','phone.json','displays.txt','clips.jsonl','checks.json','summary.json','pts.txt'}
FREEZE='8023200435b7e842f48b01474d9af52dc5585b5c';TREE='7b3bf24b59898af80bcd48d7abbba7cc9781b6d1'
PINS={'ci/duo-pose-mapping-preflight-draft/run.py':'7cf468548018778010c8cb645c636b334645326093f36cd5e2722958ba47159c',
'ci/record_shelf76.py':'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c',
'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'}
STRICT={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pairs(rows):
    d={}
    for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
    return d
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
def same(a,b):return json.dumps(a,sort_keys=True,allow_nan=False,separators=(',',':'))==json.dumps(b,sort_keys=True,allow_nan=False,separators=(',',':'))
def read(root,name,limit):
    p=root/name;s=p.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=limit,'unsafe diagnostic/source member')
    raw=p.read_bytes();t=p.lstat();need(len(raw)==s.st_size and (s.st_ino,s.st_mtime_ns,s.st_size)==(t.st_ino,t.st_mtime_ns,t.st_size),'member changed');return raw
def module(root,name,path):
    raw=read(root,path,1<<20);need(hashlib.sha256(raw).hexdigest()==PINS[path],'pinned source drift')
    spec=importlib.util.spec_from_file_location(name,root/path);m=importlib.util.module_from_spec(spec);exec(compile(raw,str(root/path),'exec'),m.__dict__);return m
def sources(repo):
    repo=Path(repo).resolve()
    need(sp.check_output(['git','--no-replace-objects','-C',str(repo),'rev-parse',FREEZE+'^{tree}'],timeout=20).decode().strip()==TREE,'official source freeze tree mismatch')
    r=module(repo,'pose_receiver_run','ci/duo-pose-mapping-preflight-draft/run.py')
    v=module(repo,'pose_receiver_cleanup','ci/exact-uuid-cleanup-v2-draft/cleanup.py')
    rec=module(repo,'pose_receiver_record','ci/record_shelf76.py')
    return r,v,rec
def authenticated(root,run,commit):
    need(re.fullmatch(r'[0-9]{1,20}',run) and re.fullmatch(r'[0-9a-f]{40}',commit),'exact receipt identity')
    root=Path(root);need(root.is_dir() and not root.is_symlink(),'private authenticated proof root')
    m=parse(read(root,'manifest.json',64<<10))
    need(type(m) is dict and set(m)=={'version','result','run','commit','files','missing'} and (m['version'],m['result'],m['run'],m['commit'])==('D09-1','fail',run,commit),'exact failed D09 receipt only')
    f=m['files'];need(type(f) is dict and {'checks.json','run.log'}<=set(f)<=ALLOWED and type(m['missing']) is list and set(m['missing'])==D09-set(f) and len(m['missing'])==len(set(m['missing'])),'exact diagnostic members')
    need({p.name for p in root.iterdir()}==set(f)|{'manifest.json'},'unexpected authenticated member')
    result={}
    for name,item in f.items():
        raw=read(root,name,32<<20);need(same(item,{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}),'member digest mismatch');result[name]=raw
    return result
def rows_from_log(raw):
    # Native xcodebuild has freeform console output, but a JSON object-shaped
    # reserved host record cannot be silently ignored if damaged/duplicated.
    records=[]
    for line in raw.decode('utf8','strict').splitlines():
        if not line.startswith('{'):continue
        try:row=parse(line)
        except ValueError:
            need(not re.match(r'^\{"(?:argv|label|exactInvocation|pose|diagnostic)"',line),'malformed reserved host record')
            continue
        if type(row) is dict and set(row)&{'argv','label','exactInvocation','pose','diagnostic'}:
            need(set(row) in ({'label','argv','code','stdout','stderr'},{'exactInvocation'},{'pose'},{'diagnostic'}),'unexpected reserved record shape');records.append(row)
    return records
def positive(contents,r,v,rec):
    report=parse(contents['checks.json'])
    need(type(report) is dict and report.get('kind')=='duo-native-pose-mapping-preflight-v1' and all(report.get(k) is False for k in ('recordingAttempted','productEvidence','physicalDeviceEvidence','sameCaseEvidence','fullEvidencePass')),'diagnostic-only scope')
    if report.get('nativeHingeVerified') is not True or report.get('mappingObserved') is not True:
        need(report.get('nativeHingeVerified') is not True and report.get('mappingObserved') is not True,'contradictory diagnostic flags')
        return {'classification':'blocked-or-incomplete-no-pose-proof','nativeHingeVerified':False,'mappingObserved':False,'productEvidence':False,'recordingAttempted':False}
    need('blocker' not in report and report.get('deviceCreated') is True,'false positive with blocker')
    uid=report['udid'];need(v.identity(uid).upper()==uid,'canonical exact UUID')
    need(report.get('cleanupConfirmed') is True and same(report.get('cleanupReport'),STRICT),'strict actual cleanup report required')
    need(contents.get('toolchain.txt')==('\n'.join(r.SDK)+'\n').encode(),'exact toolchain member')
    records=rows_from_log(contents['run.log'])
    need(records and set(records[-1])=={'diagnostic'} and same(records[-1]['diagnostic'],report),'diagnostic report/log mismatch')
    expect=['xcode','sdk','runtimes','types','before-create','create','boot','bootstatus','after-boot','model','runtime-version','fresh-apps','xcodegen','build','@invocation','pose-closed-before','@pose','pose-opened','@pose','pose-closed-after','@pose','summary','exact-tests','@diagnostic']
    names=[row.get('label') if 'label' in row else '@'+next(iter(row)).replace('exactInvocation','invocation') for row in records]
    need(names==expect,'missing/duplicate/out-of-order exact host commands')
    commands={row['label']:row for row in records if 'label' in row}
    for row in commands.values():
        need(type(row['code']) is int and row['code']==0 and type(row['stdout']) is type(row['stderr']) is str and max(len(row['stdout'].encode()),len(row['stderr'].encode()))<=1<<20,'negative or invalid command output')
    sim=r.SIM
    fixed={'xcode':['xcodebuild','-version'],'sdk':['xcrun','--sdk','iphonesimulator','--show-sdk-version'],
           'runtimes':sim+['list','runtimes','-j'],'types':sim+['list','devicetypes','-j'],'before-create':sim+['list','devices','-j'],
           'create':sim+['create',r.NAME,r.KIND,r.RT],'boot':sim+['boot',uid],'bootstatus':sim+['bootstatus',uid,'-b'],
           'after-boot':sim+['list','devices','-j'],'model':sim+['getenv',uid,'SIMULATOR_MODEL_IDENTIFIER'],'runtime-version':sim+['getenv',uid,'SIMULATOR_RUNTIME_VERSION'],
           'fresh-apps':sim+['listapps',uid],'xcodegen':['xcodegen','generate'],
           'build':['xcodebuild','build-for-testing','-quiet','-scheme','DuoReader','-project','DuoReader.xcodeproj','-derivedDataPath','build','-destination','platform=iOS Simulator,id='+uid,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=','DUO_HINGE_FLAG=HAS_XCUI_HINGE']}
    for phase in r.PHASES:fixed['pose-'+phase]=sim+['io',uid,'enumerate']
    for label,argv in fixed.items():need(commands[label]['argv']==argv,'wrong exact command '+label)
    need(commands['xcode']['stdout'].strip().splitlines()+commands['sdk']['stdout'].strip().splitlines()==r.SDK,'actual toolchain mismatch')
    runtimes=parse(commands['runtimes']['stdout'])['runtimes'];hits=[x for x in runtimes if x.get('identifier')==r.RT]
    need(len(hits)==1 and hits[0].get('isAvailable') is True and hits[0].get('version')=='27.3' and hits[0].get('buildversion')=='24C64','wrong runtime')
    types=parse(commands['types']['stdout'])['devicetypes'];need(len([x for x in types if x.get('name')=='iPhone Duo' and x.get('identifier')==r.KIND])==1,'wrong native device type')
    before=r.inventory(commands['before-create']['stdout'],v)
    need(v.identity(uid) not in before and all(x.get('name')!=r.NAME for _,x in before.values()),'preexisting device')
    need(v.identity(commands['create']['stdout'].strip()).upper()==uid,'actual create UUID mismatch')
    after=r.inventory(commands['after-boot']['stdout'],v);runtime,row=after[v.identity(uid)]
    need(runtime==r.RT and row.get('name')==r.NAME and row.get('state')=='Booted' and row.get('isAvailable') is True and row.get('deviceTypeIdentifier')==r.KIND and '/Devices/'+uid+'/data' in row.get('dataPath',''),'wrong booted device')
    need(commands['model']['stdout'].strip()=='iPhone19,4' and commands['runtime-version']['stdout'].strip()=='27.3' and 'com.jin.duoreader' not in commands['fresh-apps']['stdout'],'actual fresh model/runtime/apps mismatch')
    invocation=records[14]['exactInvocation'];need(type(invocation) is list and len(invocation)==12,'wrong exact XCTest invocation length')
    plan=invocation[4];bundle=invocation[10]
    need(type(plan) is type(bundle) is str and plan.startswith('/') and re.fullmatch(r'.+/build/Build/Products/DuoReader[^/]*\.xctestrun',plan) and bundle==plan.split('/build/Build/Products/')[0]+'/Pose.xcresult','wrong exact plan/result path')
    need(invocation==['xcodebuild','test-without-building','-quiet','-xctestrun',plan,'-destination','platform=iOS Simulator,id='+uid,'-parallel-testing-enabled','NO','-resultBundlePath',bundle,'-only-testing:'+r.CASE],'wrong actual XCTest invocation')
    for l,kind in [('summary','summary'),('exact-tests','tests')]:need(commands[l]['argv']==['xcrun','xcresulttool','get','test-results',kind,'--path',bundle],'wrong actual result query')
    summary=parse(commands['summary']['stdout']);cfg=summary.get('devicesAndConfigurations');counts={'passedTests':1,'failedTests':0,'skippedTests':0,'expectedFailures':0}
    need(summary.get('result')=='Passed' and all(type(summary.get(k)) is int and summary[k]==x for k,x in dict(counts,totalTestCount=1).items()) and type(cfg) is list and len(cfg)==1 and all(type(cfg[0].get(k)) is int and cfg[0][k]==x for k,x in counts.items()),'wrong actual test result')
    dev=cfg[0].get('device',{});need(v.identity(dev.get('deviceId'))==v.identity(uid) and dev.get('deviceName')==r.NAME and dev.get('architecture')=='arm64' and dev.get('osBuildNumber')=='24C64' and dev.get('osVersion')=='27.3' and dev.get('platform')=='iOS Simulator' and dev.get('modelName') in ('iPhone','iPhone Duo'),'wrong actual test device')
    r.exact_case(parse(commands['exact-tests']['stdout']))
    last=r.num(summary['startTime']);items=report.get('rows');need(type(items) is list and len(items)==3,'missing actual pose records')
    maps=[]
    for i,phase in enumerate(r.PHASES):
        item=items[i];need(type(item) is dict and set(item)=={'phase','request','queryStart','queryEnd','raw','ports','ackEpoch','end'} and item['phase']==phase and same(item,records[16+2*i]['pose']),'actual pose record mismatch')
        times=r.request(item['request'],phase,last);q0,q1,ack=[r.num(item[x]) for x in ('queryStart','queryEnd','ackEpoch')]
        need(times[-1]<=q0<=q1<=ack,'wrong actual host mapping/ACK chronology')
        need(item['raw']==commands['pose-'+phase]['stdout'],'raw mapping not actual same-device command')
        actual=r.maps(item['raw'],phase,rec);need(same(item['ports'],actual),'claimed ports differ from actual raw mapping')
        maps.append(actual);last=r.ended(item['end'],phase,ack)[-1]
    need(last<=r.num(summary['finishTime']),'actual summary does not bracket final pose')
    cb=set(maps[0])=={'LCD','LCD-1'};ca=set(maps[2])=={'LCD','LCD-1'};pc=all(len({m[n] for m in maps if n in m})==1 for n in ('LCD','LCD-1'))
    need(report.get('closedBothBefore') is cb and report.get('closedBothAfter') is ca and report.get('portsConsistent') is pc,'claimed capability classification mismatch')
    return {'classification':'native-pose-mapping-observed-cleanup-confirmed','nativeHingeVerified':True,'mappingObserved':True,'closedBothBefore':cb,'closedBothAfter':ca,'portsConsistent':pc,'pairedMappingPrerequisiteObserved':cb and ca and pc,'portsByPhase':dict(zip(r.PHASES,maps)),'productEvidence':False,'recordingAttempted':False}
def classify(root,run,commit,repo):
    return positive(authenticated(root,run,commit),*sources(repo))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
    print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
