"""Dormant 30-source/15-step exact second-batch checker. Never edits checkout."""
import argparse, hashlib, importlib.util, json, os, re, stat, subprocess as sp, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
MANIFEST_SHA = "0af7b533ebbb94b6f48da392a44164de55ec98ec208b9e15d6b30d59463ed4b8"
FROZEN = "78d4b4766d8e731a753e33da82a1f0bee5f955ae"
FIRST = ("E06","D05","D06","B08","C-audio","D10-archive-1","D10-archive-2")
SECOND = ("D07-V2","A03-main","A03-D10-import","A03-RTL","F03-first","F03-terms","E07","EPUB-provenance-V2")
OVERLAPS = {
    "D10-archive-2":{"DuoReader/ArchiveFileCheck.swift":"D10-archive-1","DuoReader/CollectionStore.swift":"D10-archive-1"},
    "D07-V2":{"DuoReader/CollectionStore.swift":"D10-archive-2","DuoReader/GroupEditor.swift":"D05","DuoReader/SourcePolicy.swift":"D06"},
    "A03-D10-import":{"DuoReader/PersonalShelf.swift":"D10-archive-1"},
    "A03-RTL":{"DuoReader/ReaderLayout.swift":"A03-main","DuoReader/ReaderScreen.swift":"A03-main"},
    "F03-terms":{"DuoReader/CollectionPassages.swift":"F03-first","DuoReader/PassageIndex.swift":"F03-first"},
}
def need(ok,why):
    if not ok: raise RuntimeError(why)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def git(root,*args):
    return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=60,umask=0o022)
def load_manifest(raw=None):
    if raw is None: raw=Path(__file__).with_name("manifest.json").read_bytes()
    need(sha(raw)==MANIFEST_SHA,"manifest digest mismatch")
    m=json.loads(raw)
    need(m["frozen"]==FROZEN and m["first_step_count"]==len(FIRST),"frozen scope")
    need(tuple(s["id"] for s in m["steps"])==FIRST+SECOND,"ordered steps")
    need(len(m["initial"])==len(m["final"])==30 and set(m["initial"])==set(m["final"]),"source scope")
    need(len(m["fixtures"])==49,"fixture scope")
    need(len(m["generated_epub_fixtures"]["standard"])==12 and len(m["generated_epub_fixtures"]["address"])==7,"EPUB fixture count")
    return m
def verified_first_gate(root,ref,m):
    name="ci/modular-compile-gate-draft/gate.py"
    p=root/name
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,"first gate regular")
    need(sha(p.read_bytes())==m["fixtures"][name]==sha(git(root,"show",ref+":"+name)),"first gate digest")
    spec=importlib.util.spec_from_file_location("first_batch_gate",p)
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    return g
def overlap(step,names,seen):
    known={n:seen[n] for n in names if n in seen}
    need(known==step["overlap"]==OVERLAPS.get(step["id"],{}),"unauthorized overlap "+step["id"])
def validate_first(m,first):
    steps=[]
    for module in first["modules"]:
        for i,s in enumerate(module["steps"],1):
            steps.append({"id":module["name"]+("-"+str(i) if len(module["steps"])>1 else ""),**s})
    actual=[{k:v for k,v in s.items() if k!="overlap"} for s in m["steps"][:len(FIRST)]]
    need(actual==steps,"first frozen steps changed")
    need(all(m["fixtures"].get(p)==h for p,h in first["fixtures"].items()),"first fixtures changed")
def reconstruct(root,ref=FROZEN,m=None,fixture_bytes=False):
    root=Path(root).resolve();m=m or load_manifest()
    need(re.fullmatch("[0-9a-f]{40}",ref) is not None,"full exact ref required")
    g=verified_first_gate(root,ref,m)
    g.formal(root,ref)
    git(root,"merge-base","--is-ancestor",FROZEN,ref)
    need(git(root,"show","-s","--format=%T",FROZEN).decode().strip()==m["frozen_tree"],"second frozen tree changed")
    for path,digest in m["fixtures"].items():g.source_input(root,ref,path,digest)
    first_raw=g.source_input(root,ref,"ci/modular-compile-gate-draft/manifest.json",m["first_manifest_sha"])
    validate_first(m,json.loads(first_raw))
    seen={};initial={};final={}
    with tempfile.TemporaryDirectory(prefix="second-batch-check-") as t:
        work=Path(t);tree=work/"tree";tree.mkdir()
        patchfile=work/"candidate.patch"
        for step in m["steps"]:
            try:
                raw=g.source_input(root,ref,step["path"],step["sha256"])
                patchfile.write_bytes(raw)
                rows=g.git(tree,"apply","--numstat","-z",str(patchfile)).split(b"\0")
                names={r.split(b"\t",2)[2].decode() for r in rows if r}
                need(names==set(step["pre"])==set(step["post"]),"patch path set")
                overlap(step,names,seen)
                for n in names:
                    need(re.fullmatch(r"(DuoReader|DuoReaderUITests)/[A-Za-z0-9_.-]+\.swift",n) is not None,"unexpected product path")
                    destination=tree/n
                    if n not in seen:
                        raw=g.blob(root,m["base"],n,True)
                        initial[n]=None if raw is None else sha(raw)
                        if raw is not None:
                            destination.parent.mkdir(parents=True,exist_ok=True)
                            destination.write_bytes(raw);destination.chmod(0o644)
                    current=sha(g.regular(destination)) if destination.exists() else None
                    need(current==step["pre"][n],"ordered preimage "+n)
                    seen[n]=step["id"]
                g.git(tree,"apply","--check","--whitespace=error",str(patchfile))
                g.git(tree,"apply","--whitespace=error",str(patchfile))
                for n,want in step["post"].items():
                    p=tree/n;data=g.regular(p)
                    need(stat.S_IMODE(p.lstat().st_mode)==0o644 and sha(data)==want,"postimage/mode "+n)
                    final[n]=data
            except Exception as error:
                raise RuntimeError("step "+step["id"]+" failed: "+str(error)) from error
        need(initial==m["initial"] and {p:sha(raw) for p,raw in final.items()}==m["final"],"complete initial/final pins")
        need({str(p.relative_to(tree)) for p in tree.rglob("*") if p.is_file() or p.is_symlink()}==set(final),"complete output scope")
        rules=final["DuoReader/SourcePolicy.swift"].decode().splitlines(keepends=True)
        need(sum(x.startswith("@MainActor") for x in rules)==1,"unique region rule extraction boundary")
        stop=next(i for i,x in enumerate(rules) if x.startswith("@MainActor"))
        extracted=("import Foundation\n"+"".join(x for x in rules[:stop] if not x.startswith("import "))).encode()
        need(sha(extracted)==m["generated_extracts"]["RegionRules.swift"],"exact D07 RegionRules extraction")
        # Only independent local source fixtures, no model/toolchain or app launch.
        if fixture_bytes:verify_epub_fixtures(root,work,m)
    return initial,final
def verify_epub_fixtures(root,work,m):
    draft=root/"ci/epub-chapter-provenance-v2-draft"
    # The exact address builder invokes bare 'python'. Make that subprocess
    # resolve to this same interpreter without touching the checked-in script.
    binpath=work/"bin";binpath.mkdir()
    (binpath/"python").symlink_to(Path(sys.executable).resolve())
    env={**os.environ,"PATH":str(binpath)+os.pathsep+os.environ.get("PATH","")}
    for kind,script in (("standard","make_fixtures.py"),("address","make_address_fixtures.py")):
        dest=work/kind
        sp.run([sys.executable,"-B",str(draft/script),str(dest)],env=env,check=True,timeout=60)
        actual={p.name:sha(p.read_bytes()) for p in dest.iterdir() if p.is_file() and not p.is_symlink()}
        need(actual==m["generated_epub_fixtures"][kind] and len(list(dest.iterdir()))==len(actual),"synthetic EPUB bytes "+kind)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--ref",default=FROZEN)
    p.add_argument("--fixture-bytes",action="store_true")
    a=p.parse_args()
    _,final=reconstruct(a.repo,a.ref,fixture_bytes=a.fixture_bytes)
    print("SECOND BATCH SOURCE ONLY OK",len(final),"SWIFT paths; no app or native compile")
