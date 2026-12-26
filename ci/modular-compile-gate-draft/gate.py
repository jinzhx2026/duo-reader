"""Exact six-module source-only preparation; never run against a formal branch."""
import argparse,hashlib,json,os,re,stat,subprocess as sp,tempfile
from pathlib import Path
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
FROZEN="32783c9084f9c797e7d42e445ce0e027c87b1001"
FROZEN_TREE="b958971ea04a985e7023d2df8a3bcf5de4310d95"
MANIFEST_SHA="ca139eb274e6c799f34fcda7712cf08045ec7e328bb4ea249a28a3c40a4d854c"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
EXPECTED=("E06","D05","D06","B08","C-audio","D10-archive")
INTERNAL={"DuoReader/ArchiveFileCheck.swift","DuoReader/CollectionStore.swift"}
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*args):return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=60,umask=0o022)
def manifest():
    raw=Path(__file__).with_name("manifest.json").read_bytes()
    need(sha(raw)==MANIFEST_SHA,"exact module manifest drift")
    data=json.loads(raw)
    need(data["base"]==BASE and tuple(m["name"] for m in data["modules"])==EXPECTED,"module manifest scope")
    return data
def blob(root,ref,name,allow_absent=False):
    need(re.fullmatch(r"[A-Za-z0-9_./-]+",name) is not None and ".." not in name.split("/"),"unsafe input path")
    row=git(root,"ls-tree","-z",ref,"--",name)
    if not row and allow_absent:return None
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(name.encode())+rb"\0",row) is not None,"nonregular tracked input "+name)
    return git(root,"show",ref+":"+name)
def regular(path):
    st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"nonregular file "+str(path))
    return path.read_bytes()
def source_input(root,ref,name,want):
    raw=blob(root,ref,name)
    need(sha(raw)==want and sha(regular(root/name))==want,"frozen source drift "+name)
    return raw
def formal(root,ref):
    git(root,"merge-base","--is-ancestor",BASE,ref)
    git(root,"merge-base","--is-ancestor",FROZEN,ref)
    need(git(root,"show","-s","--format=%T",FROZEN).decode().strip()==FROZEN_TREE,"frozen module tree drift")
    need(not git(root,"diff","--no-ext-diff","--name-only",BASE,ref,"--",*SCOPE),"formal product differs from integrated baseline")
def reconstruct(root,ref):
    data=manifest();formal(root,ref)
    for path,want in data["fixtures"].items():source_input(root,ref,path,want)
    seen={};initial={};final={}
    with tempfile.TemporaryDirectory(prefix="module-compile-source-") as t:
        work=Path(t);tree=work/"source";tree.mkdir()
        for module in data["modules"]:
            label=module["name"]
            for n,step in enumerate(module["steps"]):
                try:
                    patch=source_input(root,ref,step["path"],step["sha256"])
                    patchfile=work/"candidate.patch";patchfile.write_bytes(patch)
                    raw=git(tree,"apply","--numstat","-z",str(patchfile))
                    names={r.split(b"\t",2)[2].decode() for r in raw.split(b"\0") if r}
                    need(names==set(step["pre"])==set(step["post"]),"patch scope drift")
                    overlaps=names&set(seen)
                    need(not overlaps or label=="D10-archive" and n==1 and overlaps==INTERNAL and all(seen[x]==label for x in overlaps),"cross-module path overlap")
                    for name in names:
                        need(name.split("/")[0] in SCOPE and name.endswith(".swift"),"unexpected product path")
                        path=tree/name
                        if name not in seen:
                            raw=blob(root,BASE,name,True)
                            initial[name]=None if raw is None else sha(raw)
                            if raw is not None:
                                path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);path.chmod(0o644)
                        current=sha(regular(path)) if path.exists() else None
                        need(current==step["pre"][name],"ordered preimage drift "+name)
                        seen[name]=label
                    git(tree,"apply","--check","--whitespace=error",str(patchfile))
                    git(tree,"apply","--whitespace=error",str(patchfile))
                    for name,want in step["post"].items():
                        path=tree/name
                        need(stat.S_IMODE(path.lstat().st_mode)==0o644 and sha(regular(path))==want,"postimage/mode drift "+name)
                        final[name]=regular(path)
                except Exception as error:
                    raise RuntimeError(f"{label} step {n+1} source gate failed: {error}") from error
        need(len(seen)==16 and {str(p.relative_to(tree)) for p in tree.rglob("*") if p.is_file() or p.is_symlink()}==set(seen),"combined exact output scope")
    return initial,final
def assert_prepared(root,ref):
    initial,final=reconstruct(root,ref)
    mod={x for x,v in initial.items() if v is not None};new=set(initial)-mod
    actual=set(git(root,"diff","--no-ext-diff","--name-only","-z",ref,"--",*SCOPE).decode().rstrip("\0").split("\0"))-{""}
    untracked=set(git(root,"ls-files","--others","--exclude-standard","-z","--",*SCOPE).decode().rstrip("\0").split("\0"))-{""}
    need(actual==mod and untracked==new,"prepared product change scope")
    for name,raw in final.items():
        path=root/name
        need(stat.S_IMODE(path.lstat().st_mode)==0o644 and regular(path)==raw,"prepared postimage "+name)
    return final
def prepare(root,ref):
    need(git(root,"rev-parse","HEAD").decode().strip()==ref,"exact detached parent")
    need(sp.run(["git","-C",str(root),"symbolic-ref","-q","HEAD"],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==1,"detached checkout required")
    need(not git(root,"status","--short","--untracked-files=all"),"clean disposable checkout required")
    initial,final=reconstruct(root,ref)
    for name,want in initial.items():
        p=root/name
        if want is None:need(not p.exists() and not p.is_symlink(),"new product path already exists")
        else:need(sha(regular(p))==want,"checkout preimage drift")
    for name,raw in final.items():
        p=root/name;p.write_bytes(raw);p.chmod(0o644)
    assert_prepared(root,ref)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("check","prepare","verify"))
    parser.add_argument("--ref",required=True)
    a=parser.parse_args();root=Path.cwd()
    need(re.fullmatch(r"[0-9a-f]{40}",a.ref) is not None,"exact full ref required")
    if a.mode=="check":reconstruct(root,a.ref)
    elif a.mode=="prepare":prepare(root,a.ref)
    else:assert_prepared(root,a.ref)
    print("SIX MODULES SOURCE ONLY",a.mode,a.ref)
