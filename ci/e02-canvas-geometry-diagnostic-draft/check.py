"""Source-only exact E02 test diagnostic; no product/runner modifications."""
import argparse,hashlib,subprocess as sp,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ACTUAL="dc1a1d437e0492f4ad2e25baf23c6e2ad4686833"
TEST="ci/e02-continuous-native-draft/E02ContinuousNoteTests.swift"
BASE="e36eb578899ea322eb7ae3152a87f910d7792f7aef4b355d2c865d2be9774fa6"
POST="a1d19b138251643158f6449e1011b2585f084a90e31936266562175228a82b6f"
PATCH="c678b28a2534427dc244b43bdb9a90a0211183582b4b9ebc3c6c4e32a700676c"
NAME="E02ContinuousNoteTests.swift"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*args):return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=30)
def regular(p):
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,"exact regular source")
    return p.read_bytes()
def transform(raw,patch):
    need(sha(raw)==BASE and sha(patch)==PATCH,"exact preimage/patch")
    with tempfile.TemporaryDirectory(prefix="e02-geometry-test-only-") as d:
        root=Path(d);p=root/NAME;p.write_bytes(raw);pf=root/"patch";pf.write_bytes(patch)
        rows=git(root,"apply","--numstat","-z",str(pf)).rstrip(b"\0").split(b"\0")
        need(len(rows)==1 and rows[0].split(b"\t",2)[2]==NAME.encode(),"only diagnostic test path")
        git(root,"apply","--check","--whitespace=error",str(pf));git(root,"apply","--whitespace=error",str(pf));updated=regular(p)
        need(sha(updated)==POST,"exact diagnostic postimage")
        git(root,"apply","--reverse","--check",str(pf));git(root,"apply","--reverse",str(pf));need(regular(p)==raw,"exact reverse")
    return updated
def verify(repo):
    git(repo,"merge-base","--is-ancestor",ACTUAL,"HEAD")
    raw=regular(repo/TEST)
    need(raw==git(repo,"show",ACTUAL+":"+TEST)==git(repo,"show","HEAD:"+TEST),"exact actual original XCTest")
    return transform(raw,regular(HERE/"geometry-diagnostic.patch"))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    root=a.repo.resolve();result=verify(root)
    if a.out:
        output=a.out.resolve();need(output!=root and root not in output.parents,"output outside checkout")
        with output.open("xb") as f:f.write(result)
    print("E02_GEOMETRY_DIAGNOSTIC_SOURCE_ONLY_OK",sha(result))
