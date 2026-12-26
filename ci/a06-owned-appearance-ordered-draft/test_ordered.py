"""Exact b8d final aggregate source and ordered A06 scope checks, no Swift/native."""
import argparse,hashlib,importlib.util,json,os,pathlib,subprocess as sp,tempfile
P=pathlib.Path
HERE=P(__file__).resolve().parent
BASE="b8d13731ef26871b412385d8c021d0c816edcc21"
PARENT="15baf990692ab4e358e7c0dfc9afe9b01a758cce"
WORKFLOW=".github/workflows/duo-second-batch-final-d07-e06-aggregate.yml"
WF_SHA="776ce62a61c247c639e0ec84f24756f2df7a293fb0e50fbf122e509de44d77c4"
RUN="ci/d07-directory-entry-followup/run.py"
GEN="ci/d07-directory-entry-followup/build_wiring.py"
PATCH=HERE/"owned-appearance-after-second-batch.patch"
PATCH_SHA="04465cb55a3c2b91d8ff6c7dc9d596477932931092afb4f334b0b2c38568c8c5"
SHELF="DuoReader/PersonalShelf.swift";DESK="DuoReader/LampSettings.swift";NEW="DuoReader/OwnedReadingAppearance.swift"
PRE={SHELF:"2a6d294be5cc2d2891e2a5e7e59faa8f854ce02dd8133d80a5ea4e02767c3b02",DESK:"7da1bd773c28b1cf7f4dc82704aaf0acc61cd59ce8cb2bae521de221be4ae0b5"}
POST={SHELF:"6fd3aa06e6bb3034ab912571a79e82b068610d75b6c5af87cc2a4ad36147c926",DESK:"5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce",NEW:"9e207478a21b06cda3102fe110722a10eb70083b22cbf7028d729268c3f6f57a"}
ORIGINAL_SHA="7952b871d4a9abff63f5c0ac2e35f9e3719d9cc7c4b9263dc8e3a510f8a65df5"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(repo,gen_out,original_patch):
    def git(*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a])
    assert git("rev-parse","HEAD").decode().strip()==BASE and git("rev-parse","HEAD^").decode().strip()==PARENT
    assert not git("status","--short","--untracked-files=all")
    sp.run(["python3","-I","-B",GEN,"--parent",PARENT,"--out",str(gen_out)],cwd=repo,check=True)
    assert sha((repo/WORKFLOW).read_bytes())==WF_SHA and (gen_out/WORKFLOW).read_bytes()==(repo/WORKFLOW).read_bytes()
    sp.run(["python3","-I","-B",RUN,"check","--ref",BASE],cwd=repo,check=True)
    sp.run(["python3","-I","-B",RUN,"prepare","--ref",BASE],cwd=repo,check=True)
    # Re-execute actual final aggregate's exact source verifier before layering.
    os.chdir(repo)
    spec=importlib.util.spec_from_file_location("actual_final_aggregate",repo/RUN)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    prior,old,follow,manifest,g,first=mod.load(repo,BASE)
    previous=old.verify_prepared(repo,BASE,follow,g)
    assert len(previous)==30 and NEW not in previous and set(PRE)<=set(previous)
    assert all(sha((repo/n).read_bytes())==h for n,h in PRE.items()) and not (repo/NEW).exists()
    assert sha(PATCH.read_bytes())==PATCH_SHA
    assert set(r.split(b"\t",2)[2].decode() for r in git("apply","--numstat","-z",str(PATCH)).split(b"\0") if r)==set(POST)
    # Exact A06 delta (changed lines, separately per file), independent of
    # base/hunk positions. This rejects dropped or additional edits.
    original=original_patch.read_bytes()
    assert sha(original)==ORIGINAL_SHA
    def delta(data):
        result={}; path=None
        for line in data.splitlines(keepends=True):
            if line.startswith(b"diff --git "):
                path=line.split()[3][2:];result[path]=[]
            elif line.startswith((b"+",b"-")) and not line.startswith((b"+++",b"---")):
                assert path is not None;result[path].append(line)
        return result
    assert delta(PATCH.read_bytes())==delta(original)
    git("apply","--check","--whitespace=error",str(PATCH));git("apply","--whitespace=error",str(PATCH));git("diff","--check")
    assert all(sha((repo/n).read_bytes())==h for n,h in POST.items())
    assert all((repo/n).read_bytes()==raw for n,raw in previous.items() if n not in PRE)
    # Independent exact reverse restores both overlapping prepared paths,
    # preserving all D10, E07 and consent changes, not just isolated markers.
    git("apply","--reverse","--check",str(PATCH));git("apply","--reverse",str(PATCH))
    assert not (repo/NEW).exists() and all((repo/n).read_bytes()==raw for n,raw in previous.items())
    git("apply","--whitespace=error",str(PATCH))
    shelf=(repo/SHELF).read_bytes();prior=previous[SHELF]
    for marker,part in [(b"struct VolumeText: View {",0),(b"private struct JacketThumbnail:",1)]:
        assert shelf.split(marker,1)[part]==prior.split(marker,1)[part]
    assert b"PaperTools(width: region.width)" in shelf and shelf.count(b".offset(x: region.offset)")==2
    assert b"rightToLeft: direction == .rightToLeft" in shelf and b"availableWidth: region.width" in shelf
    desk=(repo/DESK).read_bytes();prior=previous[DESK]
    marker="Section {\n                deskSwitch(\"允许设备端归纳\"".encode()
    assert desk.split(marker,1)[1]==prior.split(marker,1)[1]
    assert desk.split(b"struct ReaderServiceDesk: View",1)[0]==prior.split(b"struct ReaderServiceDesk: View",1)[0]
    tracked=set(git("diff","--name-only",BASE,"--",*SCOPE).decode().splitlines())
    untracked=set(git("ls-files","--others","--",*SCOPE).decode().splitlines())
    assert tracked|untracked==set(previous)|{NEW} and len(tracked|untracked)==31
    print("PASS exact actual final 30-path source, ordered A06 31-path scope, all 28 other sources and exact prior D10/E07/consent changes preserved")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=P);p.add_argument("original_patch",type=P);a=p.parse_args();original_patch=a.original_patch.resolve()
    with tempfile.TemporaryDirectory() as t:
        folder=P(t);repo=folder/"repo"
        sp.run(["git","clone","--shared","--no-checkout",str(a.repo.resolve()),str(repo)],check=True,stdout=sp.DEVNULL)
        sp.run(["git","-C",str(repo),"checkout","--detach",BASE],check=True,stdout=sp.DEVNULL)
        verify(repo,folder/"generated",original_patch)
        os.chdir(folder)
