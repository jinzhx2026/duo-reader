"""K2-STRUCTURAL-3 exact v2 transport with independent original span coverage replay."""
import hashlib,subprocess as sp,types
from pathlib import Path
VERSION="K2-STRUCTURAL-3";KIND="knowledge-two-files-structural"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
SPAN_FREEZE="07b1b32f821f7617f26c8b3838a6f0d2cfb10da6";SPAN_TREE="f4aff50f178dcf511b278244257260db70023484"
V2="ci/knowledge-two-files-callback-prefix-v2-draft/receipt_v2.py"
SPAN="ci/knowledge-two-files-span-draft/span.py"
PINS={V2:"72cb7f71f0fa378d58f3b16d955d283a842697b4eb7f8ce35a179f064a643ddb",SPAN:"4660cc622c4c715dee7b1fe4cf1158c86c754ded11589661a1619646934bad5c"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def exact(repo,commit,name):
    p=repo/name
    need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,"unsafe exact K2 input")
    raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==PINS[name] and git(repo,"show",commit+":"+name)==git(repo,"show",SPAN_FREEZE+":"+name)==raw,"exact K2 v3 input source drift")
    return raw
def module(repo,commit,name,label):
    raw=exact(repo,commit,name);m=types.ModuleType(label);m.__file__=str(repo/name);exec(compile(raw,m.__file__,"exec"),m.__dict__);return m
def load(repo,commit):
    repo=Path(repo).resolve();need(git(repo,"rev-parse","HEAD").decode().strip()==commit,"exact tracked K2 v3 source")
    git(repo,"merge-base","--is-ancestor",SPAN_FREEZE,commit)
    need(git(repo,"show","-s","--format=%T",SPAN_FREEZE).decode().strip()==SPAN_TREE and git(repo,"ls-tree","-r",commit,"--",str(Path(SPAN).parent))==git(repo,"ls-tree","-r",SPAN_FREEZE,"--",str(Path(SPAN).parent)),"exact historical span source tree")
    v2=module(repo,commit,V2,"k2_receipt_v2_private")
    span=module(repo,commit,SPAN,"k2_span_private")
    r,v=v2.load(repo,commit)
    need(r.VERSION=="K2-STRUCTURAL-2" and r.KIND==KIND and r.RECIPIENT==RECIPIENT and v.SCHEMA=="K2-STATE-3","exact previous receipt/state identity")
    old_modules=r.modules;old_report=r.report_value
    r.VERSION=VERSION
    def modules(root,ref):
        need(Path(root).resolve()==repo and ref==commit and git(repo,"rev-parse","HEAD").decode().strip()==commit,"exact K2 v3 receipt source")
        for p in PINS:exact(repo,commit,p)
        prev=old_modules(root,ref)
        def evaluate(root,out,*,commit,expected_udid):
            return span.evaluate_with(root,out,prev.evaluate,commit=commit,expected_udid=expected_udid)
        return types.SimpleNamespace(bound=prev.bound,evaluate=evaluate,generated=prev.generated)
    def report(result):
        c=result.get("originalCoverage")
        need(type(c) is dict and set(c)=={"scope","requiredMarkers","startsBeforeActualTest","firstPTS","spanSeconds","originUncertaintySeconds","maxGapSeconds","visualReview"} and c["scope"]=="gross-original-metadata-span-only" and c["requiredMarkers"]==13 and c["startsBeforeActualTest"] is True and c["visualReview"]=="not-evaluated" and c["spanSeconds"]==result["duration"] and c["maxGapSeconds"]==result["maxGap"],"missing exact K2 original coverage result")
        return old_report(result)
    r.modules=modules;r.report_value=report
    return r,v
def pack(repo,out,stream,*,run,commit,udid):
    r,v=load(repo,commit);return r.pack(repo,out,stream,run=run,commit=commit,udid=udid)
def receive(repo,stream,out,*,run,commit,udid):
    r,v=load(repo,commit);return r.receive(repo,stream,out,run=run,commit=commit,udid=udid)
