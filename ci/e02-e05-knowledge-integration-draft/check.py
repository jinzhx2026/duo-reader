"""Exact reversible E02/E05 shared KnowledgeMap composition on actual36."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/e02-e05-knowledge-integration-draft"
PRIOR="ci/combined36-purge-filelist-draft/run.py"
MANIFEST_SHA="b55188ae780c18cd7c47983b07c744a1f6070ea404e86ad5dcfe4476a9377ddd"
KM="DuoReader/KnowledgeMap.swift";ATLAS="DuoReader/StarAtlas.swift"
E02="ci/e02-original-quote-draft/exact-quote.patch"
E05="ci/e05-scope-caption-draft/scope-caption.patch"
LAYOUT="DuoReader/ReaderLayout.swift";WINDOW="DuoReader/ReadingWindow.swift"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(rows):return sha(json.dumps(rows,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=120)
def exact(root,ref,n,h):
    p=root/n;row=git(root,"ls-tree","-z",ref,"--",n)
    need(re.fullmatch(rb"100644 blob [a-f0-9]{40}\t"+re.escape(n.encode())+rb"\0",row) is not None,"exact regular tracked source "+n)
    need(p.resolve()==p and p.is_file() and stat.S_ISREG(p.lstat().st_mode) and p.stat().st_nlink==1,"regular source "+n)
    b=p.read_bytes();need(sha(b)==sha(git(root,"show",ref+":"+n))==h,"exact source drift "+n);return b
def pathmap(tree,scope,g):
    return {n:g.regular(tree/n) for n in scope}
def apply(tree,p,scope,g,reverse=False):
    args=["--reverse"] if reverse else []
    names={a.split(b"\t",2)[2].decode() for a in g.git(tree,"apply",*args,"--numstat","-z",str(p)).split(b"\0") if a}
    need(names==scope,"exact patch path set")
    g.git(tree,"apply",*args,"--check","--whitespace=error",str(p));g.git(tree,"apply",*args,"--whitespace=error",str(p))
def prove_order(before,patches,order,prior,m,g):
    with tempfile.TemporaryDirectory(prefix="e02-e05-order-") as td:
        work=Path(td).resolve();tree=work/"tree";tree.mkdir()
        for n,raw in before.items():
            f=tree/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw);f.chmod(0o644)
        staged=[]
        for i,label in enumerate(order):
            raw,scope=patches[label];p=work/(label+".patch");p.write_bytes(raw)
            apply(tree,p,scope,g);staged.append((p,scope))
            out=pathmap(tree,before,g)
            # First stage knows the exact independent parent candidate map.
            first_map={**prior,**{n:sha(b) for n,b in out.items()}}
            if i==0:
                if label=="E02":
                    # StarAtlas remains the prior-map path, KnowledgeMap added.
                    need(mapsha(first_map)==m["independentE02"],"exact E02 independent intermediate map")
                elif label=="E05":need(mapsha(first_map)==m["independentE05"],"exact E05 independent intermediate map")
            if i==len(order)-1:need({n:sha(b) for n,b in out.items()}==m["post"],"exact combined postimages")
        need({str(x.relative_to(tree)) for x in tree.rglob("*") if x.is_file() or x.is_symlink()}==set(before),"exact product scope")
        for p,scope in reversed(staged):apply(tree,p,scope,g,reverse=True)
        need(pathmap(tree,before,g)==before,"exact independent reverse order")
    return out
def load(root,ref):
    root=Path(root).resolve();cwd=Path.cwd()
    try:
        os.chdir(root);return _load(root,ref)
    finally:os.chdir(cwd)
def _load(root,ref):
    need(re.fullmatch("[0-9a-f]{40}",ref) is not None and git(root,"rev-parse",ref).decode().strip()==ref,"exact ref")
    m=json.loads(exact(root,ref,DIR+"/manifest.json",MANIFEST_SHA))
    need(m["version"]=="E02-E05-EXACT-KNOWLEDGE-COMPOSITION-1","exact reviewed case")
    for commit,tree in ((m["anchor"],m["anchorTree"]),(m["review"],m["reviewTree"])):
        git(root,"merge-base","--is-ancestor",commit,ref)
        need(git(root,"rev-parse",commit+"^{tree}").decode().strip()==tree,"exact reviewed anchor")
    for s in m["sourceFreezes"]:
        commit,path=s["commit"],s["path"];git(root,"merge-base","--is-ancestor",commit,ref)
        need(git(root,"rev-parse",commit+"^{tree}").decode().strip()==s["tree"],"exact independent source freeze")
        need(git(root,"ls-tree","-r",ref,"--",path)==git(root,"ls-tree","-r",commit,"--",path),"exact original package scope "+path)
    for n,p in m["pins"].items():
        need(sha(git(root,"show",p["freeze"]+":"+n))==p["sha"],"exact independent frozen support")
        exact(root,ref,n,p["sha"])
    exact(root,ref,PRIOR,m["priorRunnerSHA"])
    spec=importlib.util.spec_from_file_location("reviewed_prior36_composition",root/PRIOR);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    _,_,_,_,_,follow,_,prior_map,g,_,_=prior.load(root,ref)
    initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
    need(len(initial)==len(final)==36 and prior_map==m["oldMap"] and {n:sha(b) for n,b in final.items()}==prior_map and mapsha(prior_map)==m["oldMapSHA"],"exact actual36")
    need(KM not in prior_map and ATLAS in prior_map,"exact shared path scope")
    before={KM:g.blob(root,ref,KM),ATLAS:final[ATLAS]}
    need({n:sha(b) for n,b in before.items()}==m["pre"],"exact source preimages")
    # A future strict runner can reconstruct after its disposable product preparation.
    need(sha(g.regular(root/KM)) in (m["pre"][KM],m["post"][KM]),"exact new path disk pre/post")
    need(sha(g.regular(root/ATLAS)) in (initial[ATLAS],m["pre"][ATLAS],m["post"][ATLAS]),"exact StarAtlas disk pre/post")
    patches={"E02":(exact(root,ref,E02,m["pins"][E02]["sha"]),{KM}),
             "E05":(exact(root,ref,E05,m["pins"][E05]["sha"]),{KM,ATLAS}),
             "COMPOSED":(exact(root,ref,DIR+"/composition.patch",m["patchSHA"]),{KM,ATLAS})}
    a=prove_order(before,patches,("E02","E05"),prior_map,m,g)
    b=prove_order(before,patches,("E05","E02"),prior_map,m,g)
    c=prove_order(before,patches,("COMPOSED",),prior_map,m,g)
    need(a==b==c,"exact commuting orders and composite overlay")
    initial[KM]=m["pre"][KM];final.update(a)
    need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==m["newMap"] and m["newMap"]=={**prior_map,**m["post"]} and mapsha(m["newMap"])==m["newMapSHA"],"exact integrated37 map")
    for n,h in m["hostInputs"].items():
        raw=final[n] if n in final else exact(root,ref,n,h)
        need(sha(raw)==h,"exact pure host support "+n)
        if n in final:need(sha(g.regular(root/n)) in (initial[n],h),"exact pure host worktree pre/post "+n)
    need(b"ReaderLayout" in final[WINDOW] and b"TurnPickup" in final[WINDOW] and
         b"struct ReaderLayout:" in final[LAYOUT] and b"struct TurnPickup" in final[LAYOUT],"complete actual ReadingWindow host closure")
    fixture=exact(root,ref,DIR+"/CrossScopeQuoteTests.swift",m["fixtureSHA"])
    return m,initial,final,fixture
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,default=Path.cwd());p.add_argument("--ref",required=True);a=p.parse_args()
    m,_,_,fixture=load(a.repo,a.ref)
    print("E02_E05_KNOWLEDGE_COMPOSITION_SOURCE_ONLY_OK",m["newMapSHA"],sha(fixture),flush=True)
