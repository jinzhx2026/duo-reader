"""Separate dormant K2 original metadata coverage addition, no native or receipt caller."""
import hashlib,types
from pathlib import Path
OLD="ci/knowledge-two-files-original-draft/gate.py"
OLD_SHA="1cd44cd216be0b354cd114c84e83bcd000e4c7f45667b0e15908e94049fb9be9"
INPUTS={"phone.json":4<<20,"summary.json":4<<20,"events.jsonl":256<<10,"record.log":4<<20,"xctest.log":32<<20,"pts.txt":64<<20,"decoder.json":4<<20}
TOL=0.001
ORIGIN_TOL=1.0
def need(ok,msg):
    if not ok:raise ValueError(msg)
def old(repo):
    p=repo/OLD
    need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,"unsafe exact original evaluator")
    raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==OLD_SHA,"exact old K2 original gate drift")
    m=types.ModuleType("k2_original_before_span");m.__file__=str(p);exec(compile(raw,str(p),"exec"),m.__dict__);return m
def fingerprint(m,out):
    return {p:m.sha(m.safe(out,p,n)) for p,n in INPUTS.items()}
def gross(rows,marks,pts,m):
    need(len(marks)==13 and tuple(name for name,_ in marks)==m.STAGES and len(pts)>1,"strict K2 stage/sample scope")
    earliest=m.number(rows[1]["epoch"]);test=m.number(rows[3]["epoch"]);stop=m.number(rows[-2]["epoch"])
    first=m.number(pts[0]);span=m.number(pts[-1])-first
    last=m.number(marks[-1][1])
    need(earliest<=test<=marks[0][1]<=last<=stop,"actual process and required marker order")
    need(abs(first)<=ORIGIN_TOL,"relative K2 original first PTS outside allowed origin")
    need(0<span<=stop-earliest+TOL,"K2 original span exceeds owned process duration")
    latest=stop-span
    # The true host epoch of the first recorded sample is unknown. Under
    # owned-process bounds, possible first sample lies in [request, stop-span].
    # Require *every* such offset to bracket XCTest start and the final
    # required mark. 1ms arithmetic tolerance only, not clock calibration.
    need(latest<=test+TOL and earliest+span>=last-TOL,"K2 original span cannot guarantee required event bounds")
    return dict(scope="gross-original-metadata-span-only",requiredMarkers=13,startsBeforeActualTest=True,
                firstPTS=first,spanSeconds=span,originUncertaintySeconds=max(0,latest-earliest),
                maxGapSeconds=max(b-a for a,b in zip(pts,pts[1:])),visualReview="not-evaluated")
def evaluate_with(repo,out,evaluator,*,commit,expected_udid):
    """Compose around one exact caller-pinned evaluator, not a substitute gate.

    Future separately versioned sender and receiver must bind the identical
    existing full K2 evaluator (state, generated audit and original strict
    table) in both places. This draft's standalone evaluate binds old
    original-only evaluator for offline testing, never a receipt.
    """
    repo=Path(repo).resolve();out=Path(out).resolve();m=old(repo)
    before=fingerprint(m,out)
    result=evaluator(repo,out,commit=commit,expected_udid=expected_udid)
    need(type(result) is dict and result.get("scope")=="source-identity-event-and-original-sample-metadata-only" and result.get("checkpoints")==13 and result.get("nativeVisualAcceptance")=="not-evaluated" and result.get("receipt")=="not-created" and "originalCoverage" not in result,"exact previous strict evaluator result scope")
    phone,summary=m.identity(out,expected_udid)
    rows,stages,bound=m.events(out,phone)
    _,_,marks=m.xctest_log(out,phone,summary,rows,stages)
    pts,gap=m.decode_rows(m.safe(out,"pts.txt",64<<20))
    need(m.number(result["duration"])==pts[-1]-pts[0] and m.number(result["maxGap"])==gap,"old strict result differs from span inputs")
    coverage=gross(rows,marks,pts,m)
    need(fingerprint(m,out)==before,"original coverage inputs changed during strict evaluation")
    return dict(result,originalCoverage=coverage)
def evaluate(repo,out,*,commit,expected_udid):
    m=old(Path(repo).resolve())
    return evaluate_with(repo,out,m.evaluate,commit=commit,expected_udid=expected_udid)
