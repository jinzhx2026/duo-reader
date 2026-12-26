"""Exact Open-only test runner adaptation and private receipt validation."""
import hashlib,json,os,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(CI/'share-persistence-draft'),str(CI/'exact-uuid-cleanup-v2-draft')]
import persistence as p
import cleanup as c
EXPERIMENT='actual-os-open-txt-cold-cleanup-v1'
PRE='d29d61f48bf4e1bffb66a03fb39465d4152e78f478ae38c4aad76324c892be81'
CREATE='PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)\nexport PHONE_UDID'
OLD='''import json, os, sys
sys.path.insert(0, "ci/start-ab")
import ab
r={}
ab.cleanup_device(os.environ["PHONE_UDID"],r)
print("D09_CLEANUP",json.dumps(r,sort_keys=True),flush=True)
raise SystemExit(0 if r.get("cleanupConfirmed") is True else 1)'''
NEW='''import json, os, sys
sys.path.insert(0, "ci/os-open-cleanup-draft")
import open_cleanup
open_cleanup.finish(os.environ["PHONE_UDID"])'''
def need(ok,msg):p.need(ok,msg)
def once(s,a,b):
    need(s.count(a)==1,'exact runner anchor drift');return s.replace(a,b,1)
def emit():
    s=p.emit_run();need(hashlib.sha256(s.encode()).hexdigest()==PRE,'exact prior runner drift')
    s=once(s,'case "$route" in share|open) ;; *) exit 2;; esac','case "$route" in open) ;; *) exit 2;; esac')
    s=once(s,OLD,NEW)
    # Record actual output of sole preexisting successful fresh create command,
    # after EXIT trap installation, before product build/boot. No external input.
    s=once(s,'trap cleanup EXIT\nargs=', 'trap cleanup EXIT\npython3 -I -B ci/os-open-cleanup-draft/open_cleanup.py created "$PHONE_UDID"\nargs=')
    s=once(s,CREATE,CREATE+'\nreadonly PHONE_UDID')
    return s

def created(udid):
    print('OPEN_CLEANUP_CREATED',json.dumps(dict(experiment=EXPERIMENT,uuid=c.identity(udid),runtime=c.RUNTIME),sort_keys=True),flush=True)

def finish(udid):
    result=c.cleanup(udid)
    row=dict(experiment=EXPERIMENT,uuid=c.identity(udid),runtime=c.RUNTIME,report=result)
    print('OPEN_CLEANUP_RESULT',json.dumps(row,sort_keys=True),flush=True)
    # Preserve historic marker for the exact prior consumer, no weakening.
    print('D09_CLEANUP',json.dumps(dict(cleanupConfirmed=result['cleanupConfirmed'],exactUUIDEvidence=True),sort_keys=True),flush=True)
    raise SystemExit(0 if result['cleanupConfirmed'] is True else 1)

def validate(log,phone):
    def unique(prefix):
        rows=[(i,x[len(prefix):]) for i,x in enumerate(log.splitlines()) if x.startswith(prefix)]
        need(len(rows)==1,'missing/duplicate '+prefix)
        i,raw=rows[0];return i,json.loads(raw,object_pairs_hook=c.pairs)
    begin,created=unique('OPEN_CLEANUP_CREATED ')
    boot,boot_report=unique('D09_BOOT ')
    end,result=unique('OPEN_CLEANUP_RESULT ')
    legacy,old=unique('D09_CLEANUP ')
    identity=dict(experiment=EXPERIMENT,uuid=c.identity(phone['udid']),runtime=c.RUNTIME)
    need(phone['runtime']==c.RUNTIME and phone['case']==p.m.case('open','txt'),'wrong real native phone/case')
    need(created==identity and set(result)==set(identity)|{'report'} and all(result[k]==v for k,v in identity.items()),'fresh UUID/runtime/experiment drift')
    need(begin<boot<end<legacy,'cleanup chronology')
    need(boot_report.get('stage')=='boot-freshness','actual boot freshness required')
    steps=boot_report.get('bootSteps',[])
    names=[x.get('step') for x in steps]
    need(names in (['command','status','list','model','runtime','freshness'],['command','status','list','list-retry','model','runtime','freshness']),'actual boot sequence')
    for x in steps:
        expected='timeout' if x['step']=='list' and 'list-retry' in names else 'ok'
        need(x.get('status')==expected or x['step']=='command' and x.get('status')=='nonzero','actual boot stage failed')
    r=result['report']
    expected={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
    # JSON bool type exact, not numeric aliases.
    need(json.dumps(r,sort_keys=True)==json.dumps(expected,sort_keys=True),'strict cleanup outcome not all first-try success')
    need(old=={'cleanupConfirmed':True,'exactUUIDEvidence':True} and all(type(v) is bool for v in old.values()),'incorrect legacy cleanup')
    return dict(identity,report=r)

def bound(log,phone):
    r=validate(log,phone)
    rows=[x[len('OPEN_CLEANUP_BINDING '):] for x in log.splitlines() if x.startswith('OPEN_CLEANUP_BINDING ')]
    need(len(rows)==1 and json.loads(rows[0],object_pairs_hook=c.pairs)==r,'missing or mismatched private cleanup binding')
    lines=log.splitlines()
    marker=lambda prefix:[i for i,x in enumerate(lines) if x.startswith(prefix)]
    a,b,d=marker('D09_CLEANUP '),marker('D09 ORIGINAL SAMPLE GATE OK '),marker('OPEN_CLEANUP_BINDING ')
    need(len(a)==len(b)==len(d)==1 and a[0]<b[0]<d[0],'cleanup/original/binding order')
    return r

def bind():
    proof=Path('citation-proof')
    log=p.d09.evidence_file(proof/'run.log',8<<20).decode(errors='replace')
    phone=p.d09.read_json(proof/'phone.json')
    r=validate(log,phone)
    need(not any(x.startswith('OPEN_CLEANUP_BINDING ') for x in log.splitlines()),'duplicate cleanup binding')
    print('OPEN_CLEANUP_BINDING',json.dumps(r,sort_keys=True),flush=True)

if __name__=='__main__':
    if sys.argv[1:]==['emit-run']:sys.stdout.write(emit())
    elif len(sys.argv)==3 and sys.argv[1]=='created':created(sys.argv[2])
    elif sys.argv[1:]==['bind']:bind()
    else:raise SystemExit(2)
