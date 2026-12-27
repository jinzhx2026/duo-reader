"""Exact independent A05 system/fallback restore boundary on actual 36."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/a05-system-restore-draft"
PRIOR="ci/combined36-purge-filelist-draft/run.py"
MANIFEST_SHA="826d5a7425b90c9fba0c73fa88d2666d4c374c1d41e8b8e93195513c9cdd9029"
FIXTURE_SHA="e5e8fe77b082adac60e3b9c926d31617eda6ce1e2ff9eaf5c28e9d73427f1e4c"
OLD_SHOWN=b"            let native = viewport.barEdge != nil && !viewport.layout.stacked\n            let shown = native && controlsReady && !reading\n"
NEW_SHOWN=b"            let shown = viewport.systemTools && controlsReady && !reading\n"
OLD_RESTORE=b"            if browsingOnly {\n                if viewport.barEdge == nil {\n                focusButton.glassOrb()\n"
NEW_RESTORE=b"            if browsingOnly {\n                if !viewport.systemTools {\n                focusButton.glassOrb()\n"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(mapping):return sha(json.dumps(mapping,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=120)
def reviewed(root,ref,n,h):
    p=root/n
    need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,"regular reviewed input "+n)
    raw=p.read_bytes();need(sha(raw)==sha(git(root,"show",ref+":"+n))==h,"reviewed source drift "+n);return raw
def exact_expression(before,after,support,m):
    for key,src,block in (("oldShownSHA",before,OLD_SHOWN),("newShownSHA",after,NEW_SHOWN),("oldRestoreSHA",before,OLD_RESTORE),("newRestoreSHA",after,NEW_RESTORE)):
        need(src.count(block)==1 and sha(block)==m[key],"exact route predicate "+key)
    need(before.replace(OLD_SHOWN,NEW_SHOWN).replace(OLD_RESTORE,NEW_RESTORE)==after,"only two equivalent-authority/fallback expressions changed")
    need(sha(support)==m["supportSHA"],"actual unchanged viewport source")
    system=[l for l in support.decode().splitlines() if "var systemTools:" in l]
    need(len(system)==1 and sha(system[0].encode())==m["systemToolsSHA"] and system[0]=="    var systemTools: Bool { barEdge != nil && !layout.stacked }","exact systemTools authority")
    # Check actual call sites for presentation, unique restore identifier,
    # the existing parent interaction gate, and actual fallback's safe-area.
    for line in (b".toolbar(shown ? .visible : .hidden, for: .navigationBar, .bottomBar)",b"DuoBarItem(placement: .topBarLeading) { focusButton }",b'.accessibilityIdentifier(browsingOnly ? "library-restore" : "library-focus")',b".allowsHitTesting(controlsReady)",b".accessibilityHidden(!controlsReady)",b".padding(insets)"):
        need(before.count(line)==after.count(line)==1,"unchanged actual presentation guard "+str(line))
    need(after.count(b"if !arriving {\n                    console(viewport, insets: insets)")==1,"unchanged actual console mounting")
    return dict(system=system[0],shown=NEW_SHOWN.decode().rstrip(),fallback="!viewport.systemTools")
def load(root,ref):
    root=Path(root).resolve();cwd=Path.cwd();os.chdir(root)
    try:
        need(re.fullmatch("[0-9a-f]{40}",ref) is not None,"exact ref")
        m=json.loads(reviewed(root,ref,DIR+"/manifest.json",MANIFEST_SHA));n=m["product"]
        need(m["version"]=="A05-SYSTEM-RESTORE-36-1" and len(m["oldMap"])==len(m["newMap"])==36 and set(m["oldMap"])==set(m["newMap"]) and {p for p in m["oldMap"] if m["oldMap"][p]!=m["newMap"][p]}=={n},"exact independent same36 scope")
        need(mapsha(m["oldMap"])==m["oldMapSHA"] and mapsha(m["newMap"])==m["newMapSHA"],"exact canonical 36 maps")
        git(root,"merge-base","--is-ancestor",m["anchor"],ref)
        need(git(root,"rev-parse",m["anchor"]+"^{tree}").decode().strip()==m["anchorTree"],"actual prior36 activation")
        reviewed(root,ref,PRIOR,m["priorRunnerSHA"])
        spec=importlib.util.spec_from_file_location("a05_actual_prior36",root/PRIOR);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
        _,_,_,_,_,follow,_,prior_map,g,_,_=prior.load(root,ref)
        initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
        need(prior_map==m["oldMap"] and {p:sha(b) for p,b in final.items()}==prior_map,"exact prior36 reconstruction")
        before=final[n];patch=reviewed(root,ref,DIR+"/restore.patch",m["patchSHA"])
        with tempfile.TemporaryDirectory(prefix="a05-system-restore-") as t:
            tree=Path(t)/"tree";f=tree/n;f.parent.mkdir(parents=True);f.write_bytes(before);f.chmod(0o644);pf=Path(t)/"restore.patch";pf.write_bytes(patch)
            scope={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
            need(scope=={n},"only LibraryView patch")
            g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf));after=g.regular(f)
            need(stat.S_IMODE(f.lstat().st_mode)==0o644 and {str(x.relative_to(tree)) for x in tree.rglob("*") if x.is_file() or x.is_symlink()}==scope,"exact product output")
            g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf));need(g.regular(f)==before,"exact reversible prior36")
        final[n]=after;need({p:sha(b) for p,b in final.items()}==m["newMap"],"exact other35 unchanged")
        support=reviewed(root,ref,m["support"],m["supportSHA"]);need(support==g.blob(root,m["anchor"],m["support"]),"unchanged actual HingeBookWindow")
        snippets=exact_expression(before,after,support,m)
        layout=final["DuoReader/ReaderLayout.swift"];need(sha(layout)==m["layoutSHA"],"exact actual prior ReaderLayout")
        template=reviewed(root,ref,DIR+"/Fixture.swift.in",FIXTURE_SHA).decode()
        for k,value in snippets.items():
            key="@@"+k.upper()+"@@";need(template.count(key)==1,"one extraction slot");template=template.replace(key,value)
        need("@@" not in template,"all exact extraction slots")
        return m,initial,final,template.encode(),layout
    finally:os.chdir(cwd)
def main():
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,default=Path.cwd());p.add_argument("--ref",required=True);p.add_argument("--out",type=Path);a=p.parse_args()
    m,_,_,fixture,layout=load(a.repo,a.ref)
    if a.out:
        out=a.out.resolve();root=a.repo.resolve();need(root!=out and root not in out.parents,"fixture outside checkout")
        out.mkdir()
        for n,raw in (("Fixture.swift",fixture),("ReaderLayout.swift",layout)):
            with (out/n).open("xb") as f:f.write(raw)
    print("A05_SYSTEM_RESTORE_SOURCE_ONLY_OK",m["newMapSHA"],sha(fixture),sha(layout),flush=True)
if __name__=="__main__":main()
