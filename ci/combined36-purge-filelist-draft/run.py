"""Dormant exact 36-path cue-cleared D04 successor and strict filelist adjunct."""
import argparse,hashlib,importlib.util,json,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/combined36-purge-filelist-draft"
MARKER="COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK"
OLD="ci/combined36-compile-draft/run.py"
PATCH="ci/d04-consumer-purge-followup-draft/consumer-purge.patch"
FILELIST="ci/strict-swift-filelist-draft/filelist.py"
FREEZE="9eff3c142143005d5f48949daa469c7bd8abf290"
TREE="b2db927f73ef53f2c0e3e675936f8928363c1f7a"
FILELIST_FREEZE="d6aa7b5cb473d88443f70ef9de71a6496a41ca15"
FILELIST_TREE="c69a0942af10818ed0d48abb4159812d6ccd774d"
PRODUCT="DuoReader/LibraryView.swift"
PRE="1e1bf8f9d025257238b8bf4fc1aa8ca2083459dc7b5b9034b525d2ff0dc78826"
POST="dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc"
NEW_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
OLD_MAP="72cabae89b953a923a65e2849b21592571e7a33000ea5901a139a84560092c54"
PINS={OLD:"85da8b53e0d83368b54b1f07bb646415b4e592e984d49ee43b99235a048321cf",PATCH:"832670915a381d88e2a4cbdc37c766addf4237c2e11d82023b611a76747e3a0d",FILELIST:"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d"}
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def module(root,ref,path,name):
    p=root/path;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+path],timeout=30)
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(raw)==sha(p.read_bytes())==PINS[path],"exact reviewed module drift "+path)
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def load(root,ref):
    base=module(root,ref,OLD,"old_combined36_runner")
    runner,c,third,prior,old,previous,m,new,g,first=base.load(root,ref)
    filelist=module(root,ref,FILELIST,"exact_filelist")
    g.git(root,"merge-base","--is-ancestor",FREEZE,ref)
    need(g.git(root,"show","-s","--format=%T",FREEZE).decode().strip()==TREE,"exact cue-cleared freeze tree")
    g.git(root,"merge-base","--is-ancestor",FILELIST_FREEZE,ref)
    need(g.git(root,"show","-s","--format=%T",FILELIST_FREEZE).decode().strip()==FILELIST_TREE and sha(g.blob(root,FILELIST_FREEZE,FILELIST))==PINS[FILELIST],"exact filelist freeze")
    for p in (OLD,PATCH):
        need(sha(g.blob(root,FREEZE,p))==PINS[p],"frozen predecessor source drift")
        g.source_input(root,ref,p,PINS[p])
    need(len(new["initial"])==len(new["final"])==36 and mapsha(new["final"])==OLD_MAP and new["final"][PRODUCT]==PRE,"exact old 36 map")
    finalmap={**new["final"],PRODUCT:POST}
    need(mapsha(finalmap)==NEW_MAP,"exact cue-cleared map")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf,fixture_bytes=False)
            need(initial==new["initial"] and {n:sha(v) for n,v in final.items()}==new["final"],"exact old36 postimages")
            before=final[PRODUCT]
            patch=g.source_input(rr,rf,PATCH,PINS[PATCH])
            with tempfile.TemporaryDirectory(prefix="combined36-cue-cleared-") as t:
                work=Path(t);tree=work/"tree";tree.mkdir();pf=work/"cue.patch";pf.write_bytes(patch)
                path=tree/PRODUCT;path.parent.mkdir();path.write_bytes(before);path.chmod(0o644)
                names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
                need(names=={PRODUCT},"exact single cue-cleared path")
                g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
                after=g.regular(path);need(sha(after)==POST and stat.S_IMODE(path.lstat().st_mode)==0o644,"exact cue-cleared postimage")
                g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf));need(g.regular(path)==before,"cue-cleared patch reversal")
                g.git(tree,"apply","--whitespace=error",str(pf));need(g.regular(path)==after,"cue-cleared reapplication drift")
                need({str(f.relative_to(tree)) for f in tree.rglob("*") if f.is_file() or f.is_symlink()}=={PRODUCT},"exact cue-cleared output scope")
            final[PRODUCT]=after
            need({n:sha(v) for n,v in final.items()}==finalmap,"all exact 36 successor postimages")
            return initial,final
    return runner,c,third,prior,old,Overlay(),m,finalmap,g,first,filelist
def aggregate(root,ref,runner,c,prior,old,follow,m,g,first):
    runner.DIR=DIR;runner.MARKER=MARKER
    runner.aggregate(root,ref,c,prior,old,follow,m,g,first)
def app(root,ref,prior,old,follow,g,first,filelist):
    filelist.install(first)
    prior.strict_app(root,ref,old,follow,g,first)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    runner,c,third,prior,old,follow,m,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=="check":
        follow.reconstruct(ROOT,a.ref)
        c.source_checks(ROOT,a.ref,third,follow,m,g)
        print("COMBINED36_PURGE_SOURCE_REGRESSIONS OK",flush=True)
    elif a.mode=="prepare":
        old.prepare(ROOT,a.ref,follow,g);print("COMBINED36_PURGE_SOURCE_ONLY_OK",flush=True)
    elif a.mode=="app":app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,runner,c,prior,old,follow,m,g,first)
