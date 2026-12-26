"""Actual OS Open TXT route gross original metadata span adjunct; no visual claim."""
import argparse,hashlib,json,math,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;CI=HERE.parent;OLD=CI/'os-open-native-resilience-draft/open_resilience.py';OLD_SHA='88ad36e267ce0987af6c8eb554dd679804b681a3cc65567b3f75281c5cd338ce';GATE_SHA='fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def pin(path,want):need(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and sha(path.read_bytes())==want,'exact old Open evidence source drift')
pin(OLD,OLD_SHA);pin(CI/'d09_original_gate.py',GATE_SHA);sys.path[:0]=[str(OLD.parent),str(CI)];import open_resilience as prior;import d09_original_gate as gate
need(Path(prior.__file__).resolve()==OLD and Path(gate.__file__).resolve()==CI/'d09_original_gate.py','exact original Open module path')
p=prior.p;CASE=prior.CASE;EXPERIMENT='actual-os-open-txt-cold-original-span-v1';MARKER='OPEN_ORIGINAL_GROSS_SPAN_OK ';SCOPE='gross-original-metadata-span-only';TOL=2.
# These exact stages all come from the actual frozen generated XCTest, not synthetic taps. Optional Browse/location/confirmation actions are not required.
MARKS={'01-export':('export','save-root','save'),'02-import':('open-files-root','open-file','open-with-menu','open-reader','open-reader-foreground','enter','inventory','open-collected','read','original-text','tools','listen-enabled','before-restart','reader-terminated','second-launch','second-enter','second-inventory','second-collected','second-read','second-original-text','second-tools','second-listen-enabled','after-restart','source-check-start','source-check-root','source-check-select','source-bytes-confirmed')}
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def parse(raw):return json.loads(raw,object_pairs_hook=p.d09.unique_pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def num(v):need(type(v) in (int,float) and math.isfinite(v),'finite original timing');return float(v)
def log_text(proof):return p.d09.evidence_file(proof/'run.log',8<<20).decode('utf8','strict')
def coverage(proof,log=None):
    proof=Path(proof);log=log_text(proof) if log is None else log;lines=log.splitlines();rows=[parse(x) for x in p.d09.evidence_file(proof/'clips.jsonl',128<<10).splitlines()];need(all(type(x) is dict and x.get('clip') in MARKS for x in rows),'exact original clip inventory');stamps=gate.decoder_rows(p.d09.evidence_file(proof/'pts.txt',4<<20));result={};last_stop=0.;last_line=-1
    for name,marks in MARKS.items():
        events=[x for x in rows if x['clip']==name];need([x.get('phase') for x in events]==['request','ready','released','result','stop','original'],'exact original recorder phases');req,ready,released,end,stop,original=events;start,finish=num(req['runner']),num(end['runner']);epoch=[num(x['epoch']) for x in events];need(last_stop<=start<=epoch[0]<=epoch[1]<=epoch[2]<=finish<=epoch[3]<=epoch[4]<=epoch[5],'actual ordered original recorder time');ui=[]
        for stage in marks:
            prefix='D09 '+stage+' ';hits=[(i,x[len(prefix):]) for i,x in enumerate(lines) if x.startswith(prefix)];need(len(hits)==1 and hits[0][0]>last_line,'missing, duplicate or reordered actual UI marker '+stage);last_line,raw=hits[0];need(re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',raw) is not None,'wrong native timestamp '+stage);ui.append(num(float(raw)))
        # Recorder's released event is emitted just AFTER the start ACK; a first UI mark may precede it slightly. Ready is the true recorder admission before ACK.
        need(epoch[1]<=ui[0]<=ui[-1]<=finish and all(a<=b for a,b in zip(ui,ui[1:])),'actual UI timestamp outside ready-to-finish recording window '+name)
        pts=stamps[name];first=num(pts[0]);span=num(pts[-1])-first;required=max(ui[-1]-epoch[1],ui[-1]-ui[0],finish-epoch[2]);maximum=epoch[4]-epoch[0];need(-0.01<=first<=1 and 0<span and span>=required-TOL and span<=maximum+TOL,'gross original span incompatible with actual UI/recording window '+name)
        result[name]=dict(scope=SCOPE,requiredMarkers=len(ui),firstRequiredUI=ui[0],lastRequiredUI=ui[-1],firstPTS=first,spanSeconds=span,minimumRequiredWindowSeconds=required,recorderWindowSeconds=maximum,maxGapSeconds=max(b-a for a,b in zip(pts,pts[1:])),sampleCount=len(pts));last_stop=epoch[4]
    return dict(experiment=EXPERIMENT,case=CASE,originals=result)
def bound(proof,*,require_marker=True):
    proof=Path(proof);log=log_text(proof);lines=log.splitlines();old=prior.bound(log,p.d09.read_json(proof/'phone.json'),p.d09.evidence_file(proof/'toolchain.txt',1024));r=coverage(proof,log);hits=[i for i,x in enumerate(lines) if x.startswith(MARKER)];prev=[i for i,x in enumerate(lines) if x.startswith('OPEN_CAPTURE_BINDING ')];need(len(prev)==1,'exact old Open capture marker')
    if require_marker:need(len(hits)==1 and prev[0]<hits[0] and lines[hits[0]]==MARKER+canonical(r),'missing or mismatched exact original span marker')
    else:need(not hits,'duplicate original span marker')
    return r

def bind(proof):print(MARKER+canonical(bound(proof,require_marker=False)),flush=True)
def verify(proof,run,commit):
    # Only after independent authentication of actual ciphertext / receipt. This function never authenticates age itself.
    proof=Path(proof);need(re.fullmatch(r'[0-9]{1,20}',run) is not None and re.fullmatch(r'[0-9a-f]{40}',commit) is not None,'exact authenticated actual identity');old_out,old_d09=p.OUT,p.d09.OUT;p.OUT=p.d09.OUT=proof
    try:p.validate('open')
    finally:p.OUT,p.d09.OUT=old_out,old_d09
    original=gate.verify(proof,case=CASE,manifest_run=run,manifest_commit=commit);need(original['mode']=='manifest-bound-replay','actual original receipt replay');log=log_text(proof);capture=prior.bound(log,p.d09.read_json(proof/'phone.json'),p.d09.evidence_file(proof/'toolchain.txt',1024));span=bound(proof);lines=log.splitlines();hits=[(i,parse(x[len('PERSIST_RECEIPT_BINDING '):])) for i,x in enumerate(lines) if x.startswith('PERSIST_RECEIPT_BINDING ')];si=[i for i,x in enumerate(lines) if x.startswith(MARKER)];expected=dict(version='D09-1',experiment=p.EXPERIMENT,route='open',case=CASE,run=run,commit=commit,test=p.TEST_SHA,observer=p.OBSERVERS['open'][1],originals=original['originals'],capture=capture,grossSpan=span);need(len(hits)==len(si)==1 and si[0]<hits[0][0] and canonical(hits[0][1])==canonical(expected),'exact actual Open receipt span binding missing/drift');return expected
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('action',choices=('bind','verify'));a.add_argument('--proof',type=Path,default=Path('citation-proof'));a.add_argument('--run');a.add_argument('--commit');x=a.parse_args()
    if x.action=='bind':need(x.run is None and x.commit is None,'unexpected native bind args');bind(x.proof)
    else:print('PRIVATE OPEN SPAN REPLAY VERIFIED',canonical(verify(x.proof,x.run,x.commit)))
