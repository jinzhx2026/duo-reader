"""Exact final30/final34/future35 A03 offset overlay and imported-only verification."""
import argparse,hashlib,json,pathlib,subprocess as sp,tempfile
P=pathlib.Path;HERE=P(__file__).resolve().parent
FINAL30="f3452710e0748055f2738935a79a9ad3752800af"
FINAL34="ba9cccd1dba766c38709e33d1b4df55d9e12206a"
RUN30="ci/d07-directory-entry-followup/run.py"
RUN34="ci/third-batch-compile-draft/run.py"
MANIFEST="ci/third-batch-compile-draft/manifest.json"
MANIFEST_SHA="7059eae7e50dea7c28e97b8bd66964944c107fbfe5081a66b857db7e0eb2597e"
PINS_SHA="ad9be71f7fd4aad85ae59025ebf87e3e0c46f1731b580b21377aeff9afb3da66"
A07="ci/a07-progress-preview-draft/progress-preview-after-third-batch.patch"
A07_SHA="06765d19eeea39b638b7a0aadf250cd96d0cb93c17e3984ba9d8a2449ccef647"
D04="ci/d04-removal-focus-draft/d04-removal-focus-after-third.patch"
D04_SHA="243f067818c5cfab7e6127d7a679e92b81f4ec8cf5d7edad2391ae42e706085c"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a])
def exact(root,ref,expected):
    tracked=set(git(root,"diff","--name-only",ref,"--",*SCOPE).decode().splitlines())
    untracked=set(git(root,"ls-files","--others","--",*SCOPE).decode().splitlines())
    assert tracked|untracked==set(expected)
    assert all(sha((root/n).read_bytes())==h for n,h in expected.items())
def apply(root,patch,want,names):
    assert sha(patch.read_bytes())==want
    assert {x.split(b"\t",2)[2].decode() for x in git(root,"apply","--numstat","-z",str(patch)).split(b"\0") if x}==set(names)
    git(root,"apply","--check","--whitespace=error",str(patch))
    git(root,"apply","--whitespace=error",str(patch));git(root,"diff","--check")
def verify_context(root,ref,context,m,bare,expected):
    exact(root,ref,expected)
    pins=m[context]
    used=[];current=dict(expected)
    for label in ("phone","imported"):
        part=pins[label];patch=bare if part["patch"]=="@bare-phone" else HERE/part["patch"]
        assert set(part["pre"])==set(part["post"]) and all(current[k]==v for k,v in part["pre"].items())
        apply(root,patch,part["sha256"],part["pre"]);used.append(patch)
        current.update(part["post"]);exact(root,ref,current)
        assert len(current)==len(expected)
        if label=="phone":
            for p in ("DuoReader/ReaderScreen.swift","DuoReader/ContinuousReader.swift"):
                s=(root/p).read_text();assert s.count(".offset(x: region.logicalOffset(rightToLeft: direction == .rightToLeft))")==1
            assert "(minX + maxX - containerWidth) / 2" in (root/"DuoReader/ReaderLayout.swift").read_text()
        else:
            s=(root/"DuoReader/PersonalShelf.swift").read_text()
            assert s.count(".offset(x: region.logicalOffset(rightToLeft: direction == .rightToLeft))")==2
            assert ".offset(x: region.offset)" not in s
    for patch in reversed(used):git(root,"apply","--reverse",str(patch))
    exact(root,ref,expected)
    print("PASS",context,len(expected),"exact ordered phone three paths and separate imported one path; all other bytes preserved, reversible")
def main(repo,bare):
    raw=(HERE/"ordered_pins.json").read_bytes();assert sha(raw)==PINS_SHA;m=json.loads(raw)
    with tempfile.TemporaryDirectory() as tmp:
        base=P(tmp)
        for context,ref,run in (("final30",FINAL30,RUN30),("final34",FINAL34,RUN34)):
            root=base/context;sp.run(["git","clone","--shared","--no-checkout",str(repo.resolve()),str(root)],check=True,stdout=sp.DEVNULL)
            git(root,"checkout","--detach",ref)
            for mode in ("check","prepare"):sp.run(["python3","-I","-B",run,mode,"--ref",ref],cwd=root,check=True)
            # The final34 manifest pins the exact actual final30, also read it
            # from the complete clone because final30 predates its commit.
            original=git(repo,"show",FINAL34+":"+MANIFEST)
            assert sha(original)==MANIFEST_SHA
            third=json.loads(original)
            expected=third["actual_second"]["final"] if context=="final30" else third["final"]
            verify_context(root,ref,context,m,bare,expected)
            if context=="final34":
                apply(root,root/A07,A07_SHA,("DuoReader/ReaderScreen.swift","DuoReader/ProgressPreviewDisplay.swift"))
                future={**expected,"DuoReader/ReaderScreen.swift":"1b17f6ad410d28d03eb9f6eba44baffabd517b3416500bae206312754170ce6b","DuoReader/ProgressPreviewDisplay.swift":"f64a4c31281886d0b8eec8c97f3110bafb7cde2c6ec649d8c3378b7a3e57a5ac"}
                exact(root,ref,future)
                apply(root,root/D04,D04_SHA,("DuoReader/CollectionStore.swift",))
                future["DuoReader/CollectionStore.swift"]="cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41"
                verify_context(root,ref,"future35",m,bare,future)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=P);p.add_argument("--bare-patch",type=P,required=True);a=p.parse_args();main(a.repo,a.bare_patch.resolve())
