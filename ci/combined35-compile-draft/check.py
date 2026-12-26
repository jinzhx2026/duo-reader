"""Distinct future35 ordered source checker; imports the exact reviewed third34 checker."""
import hashlib,importlib.util,json,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
SHA="5cb0ba4cec2546ba3c44471f2588cb10f8329af4e5c445fe1ef2e8c49f9af261"
THIRD="ci/third-batch-compile-draft/check.py"
THIRD_SHA="279d59ae4d8b67073260c14f3d565fd5728864d2afb7c4c79162955cb098931a"
IDS=("A07","D04","A03-phone","A03-imported")
OVERLAP={"A07":{"DuoReader/ReaderScreen.swift":"third34"},"D04":{"DuoReader/CollectionStore.swift":"third34"},"A03-phone":{"DuoReader/ContinuousReader.swift":"third34","DuoReader/ReaderLayout.swift":"third34","DuoReader/ReaderScreen.swift":"A07"},"A03-imported":{"DuoReader/PersonalShelf.swift":"third34"}}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,message):
    if not ok:raise RuntimeError(message)
def manifest():
    raw=Path(__file__).with_name("manifest.json").read_bytes()
    need(sha(raw)==SHA,"combined35 manifest drift")
    m=json.loads(raw)
    need(len(m["initial"])==len(m["final"])==35 and len(m["previous_third"]["final"])==34,"combined scope")
    need(tuple(x["id"] for x in m["steps"])==IDS,"combined ordered steps")
    need([p["id"] for p in m["host_checks"]]==["E02-annotation","A06-appearance","A07-progress","D04-removal-focus","A03-rtl-offset"],"exact five new host checks")
    return m
def load(root,ref):
    root=Path(root).resolve();path=root/THIRD
    raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+THIRD],timeout=30)
    need(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and sha(path.read_bytes())==sha(raw)==THIRD_SHA,"reviewed third checker drift")
    spec=importlib.util.spec_from_file_location("reviewed_third",path);third=importlib.util.module_from_spec(spec);spec.loader.exec_module(third)
    prior,old,base,previous,g,first=third.load(root,ref)
    m=manifest()
    g.git(root,"merge-base","--is-ancestor",m["frozen"],ref)
    g.git(root,"merge-base","--is-ancestor",m["previous_third"]["source"],ref)
    need(g.git(root,"show","-s","--format=%T",m["frozen"]).decode().strip()==m["frozen_tree"],"combined frozen source tree drift")
    for p,h in m["previous_third"]["pins"].items():
        g.source_input(root,ref,p,h)
        need(sha(g.blob(root,m["previous_third"]["source"],p))==h,"third frozen support drift "+p)
    for p,h in m["new_fixtures"].items():
        g.source_input(root,ref,p,h);need(sha(g.blob(root,m["frozen"],p))==h,"frozen new fixture drift "+p)
    ordered=json.loads(g.source_input(root,ref,"ci/a03-rtl-ordered-draft/ordered_pins.json",m["new_fixtures"]["ci/a03-rtl-ordered-draft/ordered_pins.json"]))["future35"]
    for label,key in (("A03-phone","phone"),("A03-imported","imported")):
        plan=next(s for s in m["steps"] if s["id"]==label)
        need({k:plan[k] for k in ("pre","post","sha256")}=={k:ordered[key][k] for k in ("pre","post","sha256")} and plan["path"].endswith("/"+ordered[key]["patch"]),"exact reviewed A03 future35 variant")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=base.reconstruct(rr,rf,fixture_bytes=False)
            need(initial==m["previous_third"]["initial"] and {n:sha(b) for n,b in final.items()}==m["previous_third"]["final"],"exact reviewed third34 predecessor")
            seen={n:"third34" for n in final}
            with tempfile.TemporaryDirectory(prefix="combined35-layer-") as t:
                work=Path(t);tree=work/"tree";tree.mkdir();patch=work/"candidate.patch"
                for n,b in final.items():
                    p=tree/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
                for step in m["steps"]:
                    raw=g.source_input(rr,rf,step["path"],step["sha256"])
                    need(sha(g.blob(rr,m["frozen"],step["path"]))==step["sha256"],"frozen ordered patch drift")
                    patch.write_bytes(raw)
                    names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(patch)).split(b"\0") if x}
                    need(names==set(step["pre"])==set(step["post"]),"exact patch path set")
                    overlap={n:seen[n] for n in names if n in seen}
                    need(overlap==step["overlap"]==OVERLAP[step["id"]],"exact layered overlap")
                    for n in names:
                        p=tree/n
                        if n not in seen:
                            raw=g.blob(rr,m["base"],n,True)
                            initial[n]=None if raw is None else sha(raw)
                            if raw is not None:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o644)
                        current=sha(g.regular(p)) if p.exists() else None
                        need(current==step["pre"][n],"exact ordered preimage "+n)
                        seen[n]=step["id"]
                    g.git(tree,"apply","--check","--whitespace=error",str(patch));g.git(tree,"apply","--whitespace=error",str(patch))
                    for n,h in step["post"].items():
                        p=tree/n;raw=g.regular(p)
                        need(stat.S_IMODE(p.lstat().st_mode)==0o644 and sha(raw)==h,"exact postimage "+n)
                        final[n]=raw
                need({str(p.relative_to(tree)) for p in tree.rglob("*") if p.is_file() or p.is_symlink()}==set(final),"exact 35 output paths")
            need(initial==m["initial"] and {n:sha(b) for n,b in final.items()}==m["final"],"complete 35 source pins")
            return initial,final
    return third,prior,old,Overlay(),m,g,first
def verify_extract(out,m):
    need(out.is_dir() and not out.is_symlink(),"D04 extraction directory")
    expected=m["d04_extracts"]
    need({p.name for p in out.iterdir()}==set(expected),"D04 extract file set")
    for n,h in expected.items():
        p=out/n
        need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==h,"D04 extracted actual source "+n)
def source_checks(root,ref,third,follow,m,g):
    # Preserve F04 as the exact existing source tests, not host/UI.
    third.source_checks(root,m)
    # Exercise exact reviewed D04 extractor on the complete actual prepared
    # model sources, without Swift or modifying the product checkout.
    _,final=follow.reconstruct(root,ref)
    with tempfile.TemporaryDirectory(prefix="combined35-d04-extract-") as t:
        work=Path(t);tree=work/"tree";tree.mkdir()
        for n,b in final.items():
            p=tree/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        for n in ("DuoReader/DuoReaderApp.swift","DuoReader/LibraryTexts.swift","DuoReader/LibraryCatalog.swift"):
            raw=g.blob(root,m["base"],n);need(raw==g.source_input(root,ref,n,sha(raw)),"D04 actual formal support")
            (tree/n).write_bytes(raw)
        src=root/"ci/d04-removal-focus-draft/run_host.py";g.source_input(root,ref,str(src.relative_to(root)),m["new_fixtures"][str(src.relative_to(root))])
        out=work/"extract"
        p=sp.run([sys.executable,"-I","-B",str(src),"--repo",str(tree),"--extract-only",str(out)],cwd=root,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=60)
        sys.stdout.buffer.write(p.stdout);sys.stdout.flush()
        need(p.returncode==0,"D04 exact model extraction failed");verify_extract(out,m)
    print("COMBINED35_D04_EXACT_EXTRACT_ONLY PASS",flush=True)
