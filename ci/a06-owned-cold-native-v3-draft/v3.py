"""V3 exact visible feedback proof, all previous V2 route/original/filelists retained."""
import argparse,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;CI=HERE.parent
sys.path.insert(0,str(HERE))
import source_v3 as src3
sys.path.insert(0,str(CI/"a06-owned-cold-native-v2-draft"))
import v2 as old
need=old.need;canonical=old.canonical;d09=old.d09
MARKER="A06_REAL_FILES_COLD_APPEARANCE_V3_PASS"
TRACE="A06 SLIDER FEEDBACK GATE OK "
TARGET=82;LIMIT=4
HOST="A06_BRIGHTNESS_FEEDBACK_HOST_OK"
def configure():
    need(old.src is src3.legacy,"exact old source module binding")
    old.M={**src3.M,"fixture_sha":src3.FIXTURE,"final":src3.NEW}
    old.src.EXPERIMENT=src3.EXPERIMENT
    old.src.verify_generated=src3.verify_generated
    old.MARKER=MARKER
def integer(x):
    need(re.fullmatch(r"[0-9]+",x) is not None,"actual feedback integer")
    return int(x)
def number(x):
    v=float(x);need(math.isfinite(v),"finite feedback observation");return v
def observation(fields):
    percent,samples,seconds,epoch=integer(fields[0]),integer(fields[1]),number(fields[2]),number(fields[3])
    need(64<=percent<=100 and 2<=samples<=12 and .6<=seconds<=10.,"actual stable visible percent evidence")
    return dict(percent=percent,samples=samples,seconds=seconds,epoch=epoch)
def replay(initial,steps):
    need(initial["percent"]==100 and 1<=len(steps)<=LIMIT,"exact initial percent and bounded attempts")
    pos=.5;previous_pos=1.;previous_percent=100;low=None;high=None;tried=[]
    for i,row in enumerate(steps,1):
        actual=row["percent"];requested=row["position"]
        need(row["attempt"]==i and 0<=requested<=1 and math.isclose(requested,pos,rel_tol=0,abs_tol=1e-12) and not any(abs(requested-x)<1e-9 for x in tried),"exact bounded feedback adjustment")
        tried.append(requested)
        need(actual!=previous_percent and (requested-previous_pos)*(actual-previous_percent)>0,"actual slider stalled or moved wrong direction")
        if actual==TARGET:
            need(i==len(steps),"adjusted after exact target")
            return
        if actual<TARGET:low=max(low if low is not None else requested,requested)
        else:high=min(high if high is not None else requested,requested)
        if low is not None and high is not None:
            need(low<high,"invalid actual target bracket");pos=(low+high)/2
        else:pos=min(1.,max(0.,requested+(TARGET-actual)/36.))
        previous_pos=requested;previous_percent=actual
    raise RuntimeError("exact 82 percent not reached within bounded feedback")
def trace(log):
    lines=log.splitlines()
    start=old.one(lines,"D09 a06-brightness-adjust ")
    end=old.one(lines,"D09 a06-brightness-82 ")
    init=old.one(lines,"A06_SLIDER_FEEDBACK_START ")
    need(len(init[1].split())==4,"exact initial observation fields")
    initial=observation(init[1].split())
    steps=[]
    previous_index=init[0];previous_epoch=initial["epoch"]
    need(start[0]<init[0]<end[0] and number(start[1])<initial["epoch"]<=number(end[1]) and initial["epoch"]-number(start[1])>=initial["seconds"]-.05,"initial visible sample timing")
    for i,line in enumerate(lines):
        if not line.startswith("A06_SLIDER_FEEDBACK_STEP "):continue
        f=line.split();need(len(f)==7,"exact feedback step fields")
        row=observation(f[3:]);row.update(attempt=integer(f[1]),position=number(f[2]))
        need(previous_index<i<end[0] and previous_epoch<row["epoch"]<=number(end[1]) and row["epoch"]-previous_epoch>=row["seconds"]-.05,"actual visible feedback chronology")
        previous_index=i;previous_epoch=row["epoch"];steps.append(row)
    replay(initial,steps)
    return dict(initial=initial,steps=steps,target=TARGET)
def binding(proof,run=None,commit=None):
    configure()
    proof=Path(proof)
    original,span=old.binding(proof,run,commit)
    log=d09.evidence_file(proof/"run.log",old.old.LOG_LIMIT).decode("utf8","strict")
    result=trace(log);lines=log.splitlines()
    prepared=old.one(lines,"A06_SOURCE_PREPARED ")
    host=old.one(lines,HOST);created=old.one(lines,"A06_CREATED_UUID ")
    need(host[1]=="" and prepared[0]<host[0]<created[0],"actual unique pure feedback host result before create")
    if run is not None:
        report=old.one(lines,TRACE);spanmark=old.one(lines,"A06 ORIGINAL SPAN PLAUSIBILITY OK ");marker=old.one(lines,MARKER)
        need(spanmark[0]<report[0]<marker[0] and canonical(old.parse(report[1]))==canonical(result),"actual feedback receipt marker")
    else:
        need(not any(l.startswith(TRACE) or l.startswith(MARKER) for l in lines),"repeat feedback gate prohibited")
    return original,span,result
def validate(proof=old.OUT,run=None,commit=None):
    original,span,feedback=binding(proof,run,commit)
    print("D09 ORIGINAL SAMPLE GATE OK",canonical(original),flush=True)
    print("A06 ORIGINAL SPAN PLAUSIBILITY OK",canonical(span),flush=True)
    print(TRACE+canonical(feedback),flush=True)
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("built","final","validate","verify-receipt"));p.add_argument("--ref");p.add_argument("--proof",type=Path);p.add_argument("--run");p.add_argument("--commit");a=p.parse_args()
    if a.mode in ("built","final"):
        need(a.ref is not None and a.proof is None,"exact native source ref")
        configure();old.report_built(Path.cwd(),a.ref,a.mode=="final")
    elif a.mode=="verify-receipt":
        need(a.proof is not None and a.run is not None and a.commit is not None,"authenticated extracted receipt identity")
        validate(a.proof,a.run,a.commit)
    else:
        need(a.proof is None and a.run is None and a.commit is None,"live preseal only");validate()
