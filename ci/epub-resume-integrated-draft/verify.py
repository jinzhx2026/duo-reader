"""Dormant independent integrated EPUB restore product gate (immutable Git objects only).

This verifies SOURCE ONLY. It does not apply a patch to the checkout, run
native UI, validate originals, approve release, or change historical gates.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess as sp
import sys
import tempfile

VERSION="EPUB-RESUME-INTEGRATED-1"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
BASE_TREE="bee549ee1df1ceaa7c6ca7d27088e8b2815ab907"
COMBINED_BASE="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
SCOPE=("DuoReader","Config","DuoReaderUITests","Share","project.yml")
FILE="DuoReader/PersonalShelf.swift"
PATCH="ci/epub-resume/position.patch"
PRE="baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89"
PATCH_SHA="63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2"
POST="77956f1afeb934220c76ddc456588bddcc3b2fcfa77fd110cc7b2d9ac34e0dc7"
HISTORICAL={
    "ci/format-candidates/check.py":"9a66ba79ff83c8b36d4c75fc2584eb83e2524ff175de9e55e358954de8fd0c3d",
    "ci/format-candidates/check_combined.py":"d99b8939eccd57960058f03ce30ddbe133c64469d6353fff12be27cde22fb3ce",
    "ci/format-candidates/combined-local.patch":"ba31fafb2d21cdb2a364df4e014e583549072060c9e9ae90ba2d394ba037cc0b",
}
NUMSTAT=b"71\t41\tDuoReader/PersonalShelf.swift\0"

class Drift(RuntimeError): pass
def require(ok,why):
    if not ok:raise Drift(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()

def git(repo,*args):
    result=sp.run(["git","--no-replace-objects","-C",str(repo),*args],
                  stdout=sp.PIPE,stderr=sp.PIPE,timeout=60,
                  env=dict(os.environ,GIT_NO_REPLACE_OBJECTS="1"))
    require(result.returncode==0,"Git object or check unavailable: "+args[0])
    return result.stdout

def exact_regular_blob(repo,ref,path):
    raw=git(repo,"ls-tree","-z",ref,"--",path)
    pattern=rb"100644 blob [0-9a-f]{40}\t"+re.escape(path.encode())+rb"\0"
    require(re.fullmatch(pattern,raw) is not None,"missing or wrong regular mode: "+path)
    return git(repo,"show",ref+":"+path)

def verify_historical(repo,ref,temp):
    # Verify the immutable integrated baseline using the immutable historical
    # combined verifier and exact patch, not a newer or dirty working tree.
    require(git(repo,"show","-s","--format=%T",BASE).decode().strip()==BASE_TREE,
            "historical integrated baseline tree drift")
    git(repo,"merge-base","--is-ancestor",COMBINED_BASE,BASE)
    support=temp/"historical";support.mkdir()
    for path,want in HISTORICAL.items():
        raw=exact_regular_blob(repo,BASE,path)
        require(sha(raw)==want,"historical verifier/patch digest drift: "+path)
        require(sha(exact_regular_blob(repo,ref,path))==want,
                "candidate changed historical gate/patch: "+path)
        (support/Path(path).name).write_bytes(raw)
    # The historical program's own imports are loaded only from the exact
    # two pinned Python files written above. -I ignores PYTHONPATH and user
    # site packages; explicit private path supplies the reviewed module.
    command=[sys.executable,"-I","-B","-c",
        "import sys; sys.path.insert(0,sys.argv.pop(1)); import check_combined; "
        "raise SystemExit(check_combined.main())",str(support),
        "--repo",str(repo),"--ref",BASE,"--integrated"]
    result=sp.run(command,cwd=support,stdout=sp.PIPE,stderr=sp.PIPE,
        timeout=120,env=dict(os.environ,GIT_NO_REPLACE_OBJECTS="1"))
    require(result.returncode==0 and result.stdout.decode().strip()==
        "COMBINED INTEGRATED SOURCE ONLY "+BASE+" "+HISTORICAL["ci/format-candidates/combined-local.patch"],
        "historical combined integrated source gate did not pass")

def reconstruct(repo,ref,temp):
    source=exact_regular_blob(repo,BASE,FILE)
    require(sha(source)==PRE,"historical restore source digest drift")
    patch=exact_regular_blob(repo,ref,PATCH)
    require(sha(patch)==PATCH_SHA,"reviewed EPUB restore patch digest drift")
    root=temp/"candidate";root.mkdir()
    target=root/FILE;target.parent.mkdir()
    target.write_bytes(source);target.chmod(0o644)
    patchfile=temp/"position.patch";patchfile.write_bytes(patch)
    require(git(root,"apply","--numstat","-z",str(patchfile))==NUMSTAT,
            "unexpected EPUB restore patch path or size")
    git(root,"apply","--check","--whitespace=error",str(patchfile))
    git(root,"apply","--whitespace=error",str(patchfile))
    files={str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() or p.is_symlink()}
    require(files=={FILE},"unexpected reconstructed paths")
    mode=target.lstat().st_mode
    require(stat.S_ISREG(mode) and stat.S_IMODE(mode)==0o644,
            "reconstructed output mode drift")
    data=target.read_bytes()
    require(sha(data)==POST,"reconstructed exact restore postimage drift")
    actual=exact_regular_blob(repo,ref,FILE)
    require(sha(actual)==POST and actual==data,
            "candidate restore differs from pure reviewed postimage")
    # Explicit diagnostic marker guard in addition to the exact byte hash.
    require(not any(marker in actual for marker in
                    (b"D09ReturnAX",b"d09-epub-close-anchor",b"d09-epub-restored-anchor")),
            "instrumented product is not eligible")
    return {"path":FILE,"mode":"100644","sha256":POST,"patch_sha256":PATCH_SHA}

def verify(repo,ref):
    repo=Path(repo).resolve()
    require(re.fullmatch(r"[0-9a-f]{40}",ref) is not None,
            "provide an explicit full candidate commit SHA")
    require(git(repo,"rev-parse","--verify","--end-of-options",ref+"^{commit}").decode().strip()==ref,
            "candidate commit identity drift")
    require(ref!=BASE,"candidate must descend from historical integrated baseline")
    git(repo,"merge-base","--is-ancestor",BASE,ref)
    # Compare the complete product trees, not merely touched Swift files.
    # No renamed/new/deleted paths, permission changes, hidden submodule
    # changes, broad patch or diagnostics can satisfy this exact net diff.
    raw=git(repo,"diff","--no-ext-diff","--no-textconv","--no-renames",
            "--ignore-submodules=none","--name-status","-z",BASE,ref,"--",*SCOPE)
    require(raw==b"M\0"+FILE.encode()+b"\0",
            "candidate must change exactly one formal product path")
    with tempfile.TemporaryDirectory(prefix="epub-integrated-gate-") as folder:
        temp=Path(folder)
        verify_historical(repo,ref,temp)
        result=reconstruct(repo,ref,temp)
    return dict(version=VERSION,baseline=BASE,ref=ref,**result)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",default=".")
    p.add_argument("--ref",required=True,help="exact full committed candidate SHA")
    a=p.parse_args(argv)
    try:
        result=verify(a.repo,a.ref)
        print(VERSION,"SOURCE ONLY",result["ref"],result["sha256"],result["patch_sha256"])
        return 0
    except (Drift,OSError,ValueError,sp.SubprocessError) as error:
        print(VERSION,"DRIFT GATE FAILED:",str(error))
        return 1
if __name__=="__main__":raise SystemExit(main())
