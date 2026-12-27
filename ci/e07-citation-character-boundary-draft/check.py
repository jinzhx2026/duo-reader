"""Exact dormant E07 citation grapheme-boundary patch on prior actual36."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/e07-citation-character-boundary-draft"
PRIOR="ci/combined36-purge-filelist-draft/run.py"
MANIFEST_SHA="fbe01160cfe4b776018ef299207a0431a43d9a5e54aa0b8c5b95a1aea42dc1c0"
PRODUCT="DuoReader/LocalInsightRequest.swift"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(rows):return sha(json.dumps(rows,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=120)
def exact(root,ref,n,h):
    p=root/n;row=git(root,"ls-tree","-z",ref,"--",n)
    need(re.fullmatch(rb"100644 blob [a-f0-9]{40}\t"+re.escape(n.encode())+rb"\0",row) is not None,"exact regular tracked source "+n)
    need(p.resolve()==p and p.is_file() and stat.S_ISREG(p.lstat().st_mode) and p.stat().st_nlink==1,"regular source "+n)
    raw=p.read_bytes();need(sha(raw)==sha(git(root,"show",ref+":"+n))==h,"exact source drift "+n);return raw
def load(root,ref):
    root=Path(root).resolve();cwd=Path.cwd()
    try:
        os.chdir(root);return _load(root,ref)
    finally:os.chdir(cwd)
def _load(root,ref):
    need(re.fullmatch("[0-9a-f]{40}",ref) is not None and git(root,"rev-parse",ref).decode().strip()==ref,"exact ref")
    m=json.loads(exact(root,ref,DIR+"/manifest.json",MANIFEST_SHA))
    need(m["version"]=="E07-CITATION-CHARACTER-BOUNDARY-1" and m["product"]==PRODUCT,"exact reviewed case")
    for commit,tree in ((m["anchor"],m["anchorTree"]),(m["review"],m["reviewTree"])):
        git(root,"merge-base","--is-ancestor",commit,ref);need(git(root,"rev-parse",commit+"^{tree}").decode().strip()==tree,"exact reviewed anchor")
    exact(root,ref,PRIOR,m["priorRunnerSHA"])
    spec=importlib.util.spec_from_file_location("actual36_e07",root/PRIOR);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    _,_,_,_,_,follow,_,prior_map,g,_,_=prior.load(root,ref)
    initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
    need(len(initial)==len(final)==36 and prior_map==m["oldMap"] and {n:sha(v) for n,v in final.items()}==prior_map and mapsha(prior_map)==m["oldMapSHA"],"exact actual36")
    before=final[PRODUCT];need(sha(before)==m["pre"] and prior_map[PRODUCT]==m["pre"],"exact actual preimage")
    disk=sha(g.regular(root/PRODUCT)) if os.path.lexists(root/PRODUCT) else None
    need(disk in (initial[PRODUCT],m["pre"],m["post"]),"exact actual product disk pre/post")
    for n,h in m["support"].items():
        need(sha(final[n])==h and sha(g.regular(root/n)) in (initial[n],h),"unchanged actual E07 consent/source support "+n)
    patch=exact(root,ref,DIR+"/citation-character-boundary.patch",m["patchSHA"])
    with tempfile.TemporaryDirectory(prefix="e07-character-citation-") as td:
        work=Path(td).resolve();tree=work/"tree";p=tree/PRODUCT;p.parent.mkdir(parents=True);p.write_bytes(before);p.chmod(0o644)
        pf=work/"patch.diff";pf.write_bytes(patch)
        names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
        need(names=={PRODUCT},"one existing product path")
        g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
        after=g.regular(p);need(sha(after)==m["post"],"exact postimage")
        need({str(x.relative_to(tree)) for x in tree.rglob("*") if x.is_file() or x.is_symlink()}=={PRODUCT},"exact patch path scope")
        g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf));need(g.regular(p)==before,"exact reversal")
    start=b"    static func containsExact(_ source: String, _ quote: String) -> Bool {\n";end=b"\n\n    // A citation must be in the actual supplied prompt"
    need(before.count(start)==after.count(start)==before.count(end)==after.count(end)==1,"exact helper anchors")
    a=before.split(start,1);b=after.split(start,1)
    old_func,old_tail=a[1].split(end,1);new_func,new_tail=b[1].split(end,1)
    need(a[0]==b[0] and old_tail==new_tail and old_func!=new_func,"other consent, state and formatted bytes exactly unchanged")
    need(b"Data(source.utf8).range(of: Data(quote.utf8))" in old_func and b"for start in source.indices" in new_func and b"source[start...].utf8.starts(with: bytes)" in new_func and b"source.indices.contains(end)" in new_func,"exact literal boundary gate")
    final[PRODUCT]=after
    need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==m["newMap"] and m["newMap"]=={**prior_map,PRODUCT:m["post"]} and mapsha(m["newMap"])==m["newMapSHA"],"only actual helper changed")
    fixture=exact(root,ref,DIR+"/CitationCharacterBoundaryTests.swift",m["fixtureSHA"])
    return m,initial,final,fixture
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,default=Path.cwd());p.add_argument("--ref",required=True);a=p.parse_args()
    m,_,_,fixture=load(a.repo,a.ref)
    print("E07_CITATION_CHARACTER_BOUNDARY_SOURCE_ONLY_OK",m["newMapSHA"],sha(fixture),flush=True)
