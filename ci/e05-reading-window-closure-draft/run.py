"""Dormant E05 host dependency closure for the separate E05 and grouped39-B maps."""
import argparse,hashlib,importlib.util,json,re,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/e05-reading-window-closure-draft"
EO="ci/e05-scope-37-compile-draft/run.py"
GROUP="ci/combined39-d01-e01-e04-e05-compile-draft/run.py"
LAYOUT="DuoReader/ReaderLayout.swift"
LAYOUT_SHA="66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06"
WINDOW="DuoReader/ReadingWindow.swift"
OLD_INPUTS={
 "DuoReader/LibraryTexts.swift":"051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8",
 "DuoReader/ReadingRecord.swift":"fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6",
 WINDOW:"a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff",
 "DuoReader/KnowledgeMap.swift":"a367928a70caa9e784328fa302755cb6ebece24db638b4b0ae6cb46af9dce9ed",
}
CLOSED_INPUTS={**OLD_INPUTS,LAYOUT:LAYOUT_SHA}
PINS={
 EO:("153f111085573ed6de73221fa824138f91cd93b491edc7b74408fda41509a36e","50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33","9a074e6d3187614e04182fbf417898f619e39bc9"),
 GROUP:("7c12ee2d3815df50f3b4313d3063ad3ed995b4ac9efc6b21fb15e920106920a4","7db59178f6ee96f2ef3ad4aa970a75d671dcc18e","c84b3d69ca3acaec09e7c2f5ea93b786f988baef"),
}
SCOPES={
 "e05":dict(path=EO,map="1482f5f190b8ee04965bfc611b09965ffd7a5fc48b785101d897425096fe20f5",count=37,marker="E05_SCOPE_37_STRICT_COMPILE_ONLY OK"),
 "group39-b":dict(path=GROUP,map="8d5e82f8e8d502c9fc6a303e1135139400726e8dce8e87e08975e608794e48e2",count=39,marker="COMBINED39_D01_E01_E04_E05_NEW4_AND_STRICT_APP_OK"),
}
FIXTURE="ci/e05-scope-caption-draft/E05ScopeProbe.swift"
FIXTURE_SHA="6409ba270de8a1da7da39a5f0a073b6f29b158b91fd854770e36d0e183b5a34b"
HOST_MARKER="E05 truthful local graph scope and progress isolation OK"
BOUND="E05_READING_WINDOW_EXACT_HOST_CLOSURE"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=100)
def module(root,ref,path):
    h,freeze,tree=PINS[path];p=root/path
    need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(p.read_bytes())==h,"exact frozen runner "+path)
    need(git(root,"show","-s","--format=%T",freeze).decode().strip()==tree,"exact immutable source tree")
    git(root,"merge-base","--is-ancestor",freeze,ref)
    need(sha(git(root,"show",ref+":"+path))==sha(git(root,"show",freeze+":"+path))==h,"frozen runner ref drift")
    folder=path.rsplit("/",1)[0];need(git(root,"ls-tree","-r",ref,"--",folder)==git(root,"ls-tree","-r",freeze,"--",folder),"exact old runner package")
    spec=importlib.util.spec_from_file_location("e05_window_closure_"+Path(folder).name.replace("-","_"),p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def e05_identity(e05):
    need(e05.DIR+"/run.py"==EO and e05.HOST_INPUTS==OLD_INPUTS and e05.SOURCE+"/E05ScopeProbe.swift"==FIXTURE and e05.PINS[FIXTURE]==FIXTURE_SHA and e05.HOST_MARKER==HOST_MARKER,"exact uncorrected E05 host contract")
def dependency_proof(read_window,read_layout):
    need(sha(read_window)==OLD_INPUTS[WINDOW] and sha(read_layout)==LAYOUT_SHA,"exact actual ReadingWindow/ReaderLayout support")
    t=read_window.decode("utf8","strict");u=read_layout.decode("utf8","strict")
    need(t.count("func pickup(at event: Date, translation: CGSize, corner: CGFloat) -> TurnPickup")==1
         and t.count("TurnPickup(amount:")==1 and u.count("struct TurnPickup {")==1
         and u.count("struct ReaderLayout: Equatable {")==1 and u.count("in layout: ReaderLayout")==1,
         "actual transitive TurnPickup/ReaderLayout declaration closure")
def source_inputs(root,ref,g,final):
    result={}
    for n,h in CLOSED_INPUTS.items():
        data=final[n] if n in final else g.source_input(root,ref,n,h)
        need(sha(data)==h,"exact source host closure member "+n);result[n]=data
    dependency_proof(result[WINDOW],result[LAYOUT])
    need(sha(g.source_input(root,ref,FIXTURE,FIXTURE_SHA))==FIXTURE_SHA,"exact original E05 fixture")
    return result
def prepared_inputs(root,ref,g):
    result={}
    for n,h in CLOSED_INPUTS.items():
        raw=g.regular(root/n);need(sha(raw)==h,"exact prepared host closure member "+n);result[n]=raw
    dependency_proof(result[WINDOW],result[LAYOUT])
    need(sha(g.source_input(root,ref,FIXTURE,FIXTURE_SHA))==FIXTURE_SHA,"exact original E05 fixture")
    return result
def bind_host(e05):
    # Preserve genuine old host implementation and flags, only add one
    # actual source file during the exact synchronous Swift host call.
    e05_identity(e05);original=e05.host;old=e05.HOST_INPUTS
    def corrected(root,ref,prior,g,sdk,work):
        e05_identity(e05);prepared_inputs(root,ref,g)
        need(not (work/"e05-scope").exists(),"fresh E05 executable")
        print(BOUND,LAYOUT_SHA,flush=True)
        e05.HOST_INPUTS=dict(CLOSED_INPUTS)
        try:return original(root,ref,prior,g,sdk,work)
        finally:e05.HOST_INPUTS=old
    e05.host=corrected
    return original
def load(root,ref,scope):
    spec=SCOPES[scope]
    need(re.fullmatch("[0-9a-f]{40}",ref) is not None and git(root,"rev-parse","HEAD").decode().strip()==ref,"exact source ref")
    e05_reference=module(root,ref,EO);e05_identity(e05_reference)
    m=e05_reference if scope=="e05" else module(root,ref,GROUP)
    context=m.load(root,ref)
    base,prior,old,follow,finalmap,g,first,filelist=context[:8]
    need(m.MARKER==spec["marker"] and len(finalmap)==spec["count"] and mapsha(finalmap)==spec["map"] and finalmap[LAYOUT]==LAYOUT_SHA,"exact independent product map including ReaderLayout")
    e05=m if scope=="e05" else context[-1]
    e05_identity(e05)
    if scope=="group39-b":need(m.HOSTS==("D01","E01","E04","E05"),"exact four prior host groups")
    class Closure:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=follow.reconstruct(rr,rf,fixture_bytes)
            need(len(initial)==len(final)==spec["count"] and {n:sha(b) for n,b in final.items()}==finalmap,"unchanged exact product postimages")
            source_inputs(rr,rf,g,final)
            return initial,final
    context=context[:3]+(Closure(),)+context[4:]
    return m,context,e05
def run(root,ref,scope,mode):
    m,ctx,e05=load(root,ref,scope)
    base,prior,old,follow,finalmap,g,first,filelist=ctx[:8]
    if mode=="check":
        if scope=="e05":m.source_check(root,ref,follow,g)
        else:m.source_check(root,ref,follow,g,*ctx[8:])
        print("E05_HOST_CLOSURE_SOURCE_OK",scope,LAYOUT_SHA,flush=True)
    elif mode=="prepare":
        old.prepare(root,ref,follow,g)
        prepared_inputs(root,ref,g)
        print(m.PREP,flush=True)
        print("E05_HOST_CLOSURE_PREPARED_OK",scope,LAYOUT_SHA,flush=True)
    elif mode=="app":
        base.app(root,ref,prior,old,follow,g,first,filelist)
    else:
        original=bind_host(e05)
        try:
            if scope=="e05":m.aggregate(root,ref,base,prior,old,follow,g,first,filelist)
            else:m.aggregate(root,ref,prior,old,follow,g,first,*ctx[8:])
        finally:e05.host=original
        print("E05_HOST_CLOSURE_STRICT_COMPILE_OK",scope,LAYOUT_SHA,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("scope",choices=tuple(SCOPES));p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args();run(Path.cwd(),a.ref,a.scope,a.mode)
