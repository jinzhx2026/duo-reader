"""Dormant #410 distinct actual interrupted-suggestion native driver; no CLI."""
import hashlib,os,sys,types
from pathlib import Path
import prepare
PINS={'ci/f04-native-host-draft/state.py':'dd3c66bce8386a80dfadc3cd05fc825de86c8dfddc36ba3b13486a0e4d5d5432','ci/f04-native-host-draft/host.py':'c09e2900933d356caa21b0a170f2669dc7c0cae55611c65cee93cae04451533d','ci/f04-native-host-draft/lifecycle.py':'d874422d732cf849c72ef98368c987b2091f582e1c9eb1efc3405afec22c3af2'}
CASE=prepare.CASE;STAGES=prepare.STAGES
HOST_POST='56735af8caac8b7d232472384999d96d63641ba49f2f5f99442becfeeebef694';LIFE_POST='5d3307a5cee59ecb45b96366eb862031a15e6e1ba43f4354c7277f9b81f58f73'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def source(repo,name):
    p=repo/name;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==PINS[name],'exact reviewed shared host source '+name);return raw

def load(raw,path,name):
    m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m

def state_module(repo):
    p='ci/f04-native-host-draft/state.py';s=load(source(repo,p),repo/p,'f04_interrupt_state');base=s.invariant
    s.STAGES=STAGES
    def invariant(rows):
        value=base(rows)
        import plistlib
        fixture=plistlib.loads(rows['fixture'])
        for digest in s.ORIGINALS:need(fixture['owned.'+digest+'.paragraph']==b'Optional(1)','exact serialized baseline anchor mismatch')
        return value
    def validate_prefix(snapshots):
        need(tuple(snapshots)==STAGES[:len(snapshots)] and 1<=len(snapshots)<=len(STAGES),'actual interrupt checkpoint order')
        baseline=None;grouped=None;ungrouped=None
        for stage,rows in snapshots.items():
            current=invariant(rows)
            if baseline is None:baseline=current
            need(current==baseline,'actual interrupted original/catalog/record/anchor changed')
            raw=rows['decision'];active=stage in STAGES[:4]
            need(s.jsonobj(raw)==[s.expected(active)],'actual grouped/reopened or ungrouped decision mismatch')
            if active:
                if grouped is None:grouped=raw
                need(raw==grouped,'actual grouped decision changed across direct interruption')
            else:
                if ungrouped is None:ungrouped=raw
                need(raw==ungrouped,'actual ungrouped decision changed on final restart')
        return dict(scope='actual-f04-interrupted-state',stages=len(snapshots),sourceDigests=list(s.ORIGINALS))
    s.invariant=invariant;s.validate_prefix=validate_prefix
    return s

def once(s,a,b,n=1):need(s.count(a)==n,'exact shared host/lifecycle anchor '+a[:60]);return s.replace(a,b)
def host_source(repo):
    raw=source(repo,'ci/f04-native-host-draft/host.py').decode()
    raw=once(raw,'testUnreadableDecisionHidesManualGroup','testInterruptedSuggestionSheetReopen')
    raw=once(raw,'DuoF04-','DuoF04Interrupt-',2)
    raw=once(raw,'f04-native-','f04-interrupt-',4)
    raw=once(raw,"'f04-state'","'f04-interrupted-state'",2)
    return raw.encode()

def lifecycle_source(repo):
    raw=source(repo,'ci/f04-native-host-draft/lifecycle.py').decode()
    raw=once(raw,'testUnreadableDecisionHidesManualGroup','testInterruptedSuggestionSheetReopen')
    raw=once(raw,"'DuoF04-'","'DuoF04Interrupt-'")
    raw=once(raw,"'01-f04'","'01-f04-interrupted'")
    raw=once(raw,"'01-f04.mp4'","'01-f04-interrupted.mp4'")
    raw=once(raw,'b\'"01-f04"\'','b\'"01-f04-interrupted"\'')
    raw=once(raw,"result['stages']==7","result['stages']==6")
    raw=once(raw,"replayed['stages']==7","replayed['stages']==6")
    raw=once(raw,"scope='structural-only',checkpoints=7","scope='structural-interrupted-only',checkpoints=6")
    old="st.need(all(start-2<=t<=cap<=ack<=finish+2 for t,cap,ack in replayed['checkpointEpochs'].values()),'actual F04 checkpoint window')"
    new=old+";interrupt_binding(h.read(out,out/'xctest.log',32<<20),replayed['checkpointEpochs'])"
    raw=once(raw,old,new)
    raw=once(raw,"st.need(pts[-1]-pts[0]>=finish-start-2 and pts[-1]-pts[0]<=rec_stop-rec_start+5,", "st.need(-.01<=pts[0]<=1. and pts[-1]-pts[0]>=finish-start-2 and pts[-1]-pts[0]<=rec_stop-rec_start+5,")
    return raw.encode()

def interrupt_binding(log,times):
    import math,re
    rows=[]
    for line in log.decode('utf8','strict').splitlines():
        m=re.fullmatch(r'\s*F04_INTERRUPT_(STAGE|ACTION) ([a-z-]+) ([0-9.]+)\s*',line)
        if m:
            t=float(m[3]);need(math.isfinite(t) and t>0,'actual interruption timestamp');rows.append((m[1],m[2],t))
    order=[('STAGE','grouped'),('STAGE','list-open'),('ACTION','terminate'),('ACTION','not-running'),('STAGE','interrupted'),('ACTION','relaunch'),('STAGE','reopened'),('STAGE','ungrouped'),('STAGE','final')]
    need([(k,n) for k,n,_ in rows]==order and all(a[2]<b[2] for a,b in zip(rows,rows[1:])),'actual direct interruption/reopen marker order')
    need(all(times[n][0]==t for k,n,t in rows if k=='STAGE'),'actual #410 runner request/marker mismatch')
    byname={n:t for _,n,t in rows}
    need(times['list-open'][1]<=byname['terminate'] and times['interrupted'][1]<=byname['relaunch'],'interruption preceded actual state capture')
    return dict(scope='actual-test-interruption-markers-not-os-process-optical-proof',actions=[n for k,n,_ in rows if k=='ACTION'])

def modules(repo):
    repo=Path(repo).resolve();state=state_module(repo);raw=host_source(repo);life=lifecycle_source(repo)
    need(sha(raw)==HOST_POST and sha(life)==LIFE_POST,'exact interrupted host/lifecycle postimage drift')
    previous={k:sys.modules.get(k) for k in ('state','host','prepare_runner')}
    try:
        sys.modules['state']=state;host=load(raw,repo/'ci/f04-native-host-draft/host.py','f04_interrupt_host');sys.modules['host']=host
        old_replay=host.replay
        def replay(h,out,identity):
            result=old_replay(h,out,identity);times=[result['checkpointEpochs'][n] for n in STAGES]
            need(all(a[1]<=b[0] for a,b in zip(times,times[1:])),'checkpoint overlap before prior capture')
            return result
        host.replay=replay;sys.modules['prepare_runner']=prepare
        l=types.ModuleType('f04_interrupt_lifecycle');l.__file__=str(repo/'ci/f04-native-host-draft/lifecycle.py');l.interrupt_binding=interrupt_binding
        exec(compile(life,l.__file__,'exec'),l.__dict__)
    finally:
        for k,v in previous.items():
            if v is None:sys.modules.pop(k,None)
            else:sys.modules[k]=v
    need(host.CASE==l.CASE==CASE and l.st is state and l.fhost is host,'exact #410 source/host/case binding')
    return dict(state=state,host=host,lifecycle=l)
def compile_lifecycle(repo):return modules(repo)['lifecycle']
