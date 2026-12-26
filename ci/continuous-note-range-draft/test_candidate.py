"""Offline exact source scope and actual callback linkage; no Swift/UI claim."""
import argparse,hashlib,pathlib,subprocess as sp,tempfile,unittest
P=pathlib.Path
HERE=P(__file__).resolve().parent
BASE="b8d13731ef26871b412385d8c021d0c816edcc21"
PATCH="e8834eab78ce4508e5bf9e0d8213d7c93492f37db85ab44e3099c45598ed1c46"
PRE={"DuoReader/ReadingRecord.swift":"40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061","DuoReader/ContinuousReader.swift":"1207f69f9c35a9315ce18b2ac5bac790c4c8a2b360624455f5bd1e7a85fcde49"}
POST={"DuoReader/ReadingRecord.swift":"fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6","DuoReader/ContinuousReader.swift":"e76897e46d3578a1fdb9024e9c5520b939469d7fa35a7b5f8ccc0e4b30835d71"}
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(repo):
    def git(*args):return sp.check_output(["git","-C",str(repo),*args])
    patch=HERE/"continuous-note-range.patch"
    assert sha(patch.read_bytes())==PATCH
    assert git("rev-parse","HEAD").decode().strip()==BASE
    assert not git("status","--porcelain")
    for path,digest in PRE.items():assert sha((repo/path).read_bytes())==digest
    git("apply","--check","--whitespace=error",str(patch))
    git("apply","--whitespace=error",str(patch))
    assert set(git("diff","--name-only").decode().splitlines())==set(POST)
    for path,digest in POST.items():assert sha((repo/path).read_bytes())==digest
    git("diff","--check")
    # Exact actual entry callback: validity and transaction before shared
    # reading commit and invocation of the existing note editor.
    view=(repo/"DuoReader/ContinuousReader.swift").read_text()
    entry=view.split("onOffset: { offset in",1)[1].split("})",1)[0]
    assert "annotationTarget(at: offset, edition: source.storageKey, into: &next)" in entry
    assert entry.index("guard let target")<entry.index("record = next")<entry.index("onQuote?(target.page, target.quote)")
    assert "edition.save" not in entry and "paragraphRange" not in entry
    record=(repo/"DuoReader/ReadingRecord.swift").read_text()
    transaction=record.split("func annotationTarget",1)[1].split("@discardableResult",1)[0]
    assert transaction.index("guard offset < end")<transaction.index("let original")
    assert transaction.index("while character < original.endIndex")<transaction.index("let paragraph")
    assert transaction.index("guard !quote.isEmpty")<transaction.index("guard resume(")
    return True
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=P);a=p.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        repo=P(temp)/"repo";sp.run(["git","clone","--shared","--no-checkout",str(a.repo.resolve()),str(repo)],check=True,stdout=sp.DEVNULL)
        sp.run(["git","-C",str(repo),"checkout","--detach",BASE],check=True,stdout=sp.DEVNULL)
        assert verify(repo)
        print("PASS exact independent two-path patch, original double-tap route and atomic boundary ordering (offline source checks only)")
