"""V4 exact real precision-button feedback; preserve prior compiler/cold/original gates."""
import argparse,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;CI=HERE.parent
sys.path.insert(0,str(HERE))
import source_v4 as src4
sys.path.insert(0,str(CI/"a06-owned-cold-native-v2-draft"))
import v2 as old
need=old.need;canonical=old.canonical;d09=old.d09
MARKER="A06_REAL_FILES_COLD_APPEARANCE_V4_PASS"
TRACE="A06 PRECISION STEP GATE OK "
HOST="A06_PAPER_BRIGHTNESS_PRECISION_HOST_OK"
HOST_SOURCE="A06_PRECISION_HOST_SOURCE "+src4.HOST_SHA
TARGET=82;LIMIT=18
INCREASE="desk-brightness-increase";DECREASE="desk-brightness-decrease"
def configure():
    need(old.src is src4.legacy,"exact old source module binding")
    old.M={**src4.M,"fixture_sha":src4.FIXTURE,"final":src4.NEW}
    old.src.EXPERIMENT=src4.EXPERIMENT
    old.src.verify_generated=src4.verify_generated
    old.MARKER=MARKER
def integer(x):
    need(re.fullmatch(r"[0-9]+",x) is not None,"actual precision integer")
    return int(x)
def number(x):
    v=float(x);need(math.isfinite(v),"finite actual precision observation");return v
def observation(fields):
    need(len(fields)==4,"exact observed stable percent fields")
    percent,samples,seconds,epoch=integer(fields[0]),integer(fields[1]),number(fields[2]),number(fields[3])
    need(64<=percent<=100 and 2<=samples<=12 and .6<=seconds<=10.,"actual stable visible percent evidence")
    return dict(percent=percent,samples=samples,seconds=seconds,epoch=epoch)
def replay(initial,slider,steps):
    need(initial["percent"]==100 and slider["position"]==.5 and 64<=slider["percent"]<100,"normal slider first from actual initial100")
    prev=slider["percent"];exercise_both=prev==TARGET;limit=2 if exercise_both else abs(TARGET-prev)
    need(1<=limit<=LIMIT and len(steps)==limit,"exact bounded real precision tap count")
    for i,row in enumerate(steps,1):
        inc=not (exercise_both and i==1) and prev<TARGET
        wanted=INCREASE if inc else DECREASE
        need(row["attempt"]==i and row["control"]==wanted and row["percent"]==prev+(1 if inc else -1),"each real visible precision tap must move exactly one percent")
        prev=row["percent"]
    need(prev==TARGET,"exact 82 percent not reached")
def trace(log):
    lines=log.splitlines();start=old.one(lines,"D09 a06-brightness-adjust ");end=old.one(lines,"D09 a06-brightness-82 ")
    init=old.one(lines,"A06_PRECISION_START ");sliderline=old.one(lines,"A06_PRECISION_SLIDER ")
    initial=observation(init[1].split());s=sliderline[1].split();need(len(s)==6,"exact slider request and observation")
    slider=observation(s[2:]);slider.update(position=number(s[0]),actionEpoch=number(s[1]))
    t0,t1=number(start[1]),number(end[1]);need(start[0]<init[0]<sliderline[0]<end[0] and t0<initial["epoch"]<=slider["actionEpoch"]<slider["epoch"]<=t1,"actual slider chronology")
    need(initial["epoch"]-t0>=initial["seconds"]-.05 and slider["epoch"]-slider["actionEpoch"]>=slider["seconds"]-.05,"actual stable sample interval")
    previous_index=sliderline[0];previous_epoch=slider["epoch"];steps=[]
    for i,line in enumerate(lines):
        if not line.startswith("A06_PRECISION_STEP "):continue
        f=line.split();need(len(f)==8,"exact precision step fields")
        row=observation(f[4:]);row.update(attempt=integer(f[1]),control=f[2],actionEpoch=number(f[3]))
        need(previous_index<i<end[0] and previous_epoch<=row["actionEpoch"]<row["epoch"]<=t1 and row["epoch"]-row["actionEpoch"]>=row["seconds"]-.05,"actual visible tap/settled chronology")
        previous_index=i;previous_epoch=row["epoch"];steps.append(row)
    need(not any(l.startswith("A06_SLIDER_FEEDBACK_") for l in lines),"old failed V3 feedback is not V4 evidence")
    replay(initial,slider,steps)
    return dict(initial=initial,slider=slider,steps=steps,target=TARGET)
def binding(proof,run=None,commit=None):
    configure();proof=Path(proof);original,span=old.binding(proof,run,commit)
    log=d09.evidence_file(proof/"run.log",old.old.LOG_LIMIT).decode("utf8","strict")
    result=trace(log);lines=log.splitlines()
    prepared=old.one(lines,"A06_SOURCE_PREPARED ");host_source=old.one(lines,HOST_SOURCE);host=old.one(lines,HOST);created=old.one(lines,"A06_CREATED_UUID ")
    need(host_source[1]==host[1]=="" and prepared[0]<host_source[0]<host[0]<created[0],"exact extracted product host before actual device creation")
    if run is not None:
        report=old.one(lines,TRACE);spanmark=old.one(lines,"A06 ORIGINAL SPAN PLAUSIBILITY OK ");marker=old.one(lines,MARKER)
        need(spanmark[0]<report[0]<marker[0] and canonical(old.parse(report[1]))==canonical(result),"actual distinct precision receipt marker")
    else:need(not any(l.startswith(TRACE) or l.startswith(MARKER) for l in lines),"repeat precision gate prohibited")
    return original,span,result
def validate(proof=old.OUT,run=None,commit=None):
    original,span,precision=binding(proof,run,commit)
    print("D09 ORIGINAL SAMPLE GATE OK",canonical(original),flush=True)
    print("A06 ORIGINAL SPAN PLAUSIBILITY OK",canonical(span),flush=True)
    print(TRACE+canonical(precision),flush=True)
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
