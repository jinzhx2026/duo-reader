"""Exact b8d final aggregate source and ordered E02 scope checks, no Swift/native."""
import argparse,hashlib,importlib.util,json,os,pathlib,subprocess as sp,tempfile
P=pathlib.Path
HERE=P(__file__).resolve().parent
BASE="b8d13731ef26871b412385d8c021d0c816edcc21"
PARENT="15baf990692ab4e358e7c0dfc9afe9b01a758cce"
WORKFLOW=".github/workflows/duo-second-batch-final-d07-e06-aggregate.yml"
WF_SHA="776ce62a61c247c639e0ec84f24756f2df7a293fb0e50fbf122e509de44d77c4"
RUN="ci/d07-directory-entry-followup/run.py"
GEN="ci/d07-directory-entry-followup/build_wiring.py"
PATCH=HERE/"continuous-note-range-after-second-batch.patch"
PATCH_SHA="0094b569841da35dfc523214bb0237b20ea94f848cef660d1c53ed8696dbd3d3"
READER="DuoReader/ContinuousReader.swift";RECORD="DuoReader/ReadingRecord.swift"
PRE={READER:"7f2ab10e93712866d06366bd3636d7e049c7f29c6a9ad0354bf66a2920c46cea",RECORD:"40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061"}
POST={READER:"fdf83ca9a7fa3798f1be21c0f956649194a32b65ab70b85d66d0830d627f6aa6",RECORD:"fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6"}
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(repo,gen_out):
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
    assert len(previous)==30 and RECORD not in previous
    prior_reader=previous[READER]
    assert all(sha((repo/n).read_bytes())==h for n,h in PRE.items())
    assert sha(PATCH.read_bytes())==PATCH_SHA
    assert set(r.split(b"\t",2)[2].decode() for r in git("apply","--numstat","-z",str(PATCH)).split(b"\0") if r)==set(PRE)
    git("apply","--check","--whitespace=error",str(PATCH));git("apply","--whitespace=error",str(PATCH));git("diff","--check")
    assert all(sha((repo/n).read_bytes())==h for n,h in POST.items())
    assert all((repo/n).read_bytes()==raw for n,raw in previous.items() if n!=READER)
    # Entire A03 ContinuousReader text outside the one original callback is
    # byte-identical after E02; no toolbar, RTL, metrics or other gesture change.
    after_reader=(repo/READER).read_bytes()
    marker=b"onOffset: { offset in\n"
    end=b"        })\n"
    def split(raw):
        assert raw.count(marker)==1
        pre,tail=raw.split(marker,1);inside,post=tail.split(end,1)
        return pre+marker,inside,end+post
    bpre,bbody,bpost=split(prior_reader);apre,abody,apost=split(after_reader)
    assert (bpre,bpost)==(apre,apost)
    assert b"edition.save(offset" in bbody and b"annotationTarget(at: offset" in abody
    assert abody.index(b"guard let target")<abody.index(b"record = next")<abody.index(b"onQuote?(target.page, target.quote)")
    tracked=set(git("diff","--name-only",BASE,"--",*SCOPE).decode().splitlines())
    untracked=set(git("ls-files","--others","--",*SCOPE).decode().splitlines())
    assert tracked|untracked==set(previous)|{RECORD} and len(tracked|untracked)==31
    print("PASS exact actual final 30-path source, ordered E02 31-path scope, all 29 other sources and existing A03 behavior preserved")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=P);a=p.parse_args()
    with tempfile.TemporaryDirectory() as t:
        folder=P(t);repo=folder/"repo"
        sp.run(["git","clone","--shared","--no-checkout",str(a.repo.resolve()),str(repo)],check=True,stdout=sp.DEVNULL)
        sp.run(["git","-C",str(repo),"checkout","--detach",BASE],check=True,stdout=sp.DEVNULL)
        verify(repo,folder/"generated")
        os.chdir(folder)
