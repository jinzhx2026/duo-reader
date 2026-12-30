"""Add exact cold companion fixture and non-entrypoint donor helper to prepared private inputs."""
import argparse,hashlib
from pathlib import Path

def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument("source",type=Path);a.add_argument("fixture",type=Path)
    args=a.parse_args(); source=args.source; fixture=args.fixture
    assert source.is_dir() and not source.is_symlink() and fixture.is_dir() and not fixture.is_symlink()
    expected={"HarborAnchorSentence.docx","HarborAnchorLongControl.docx","HarborAnchorSentence.frame","HarborAnchorLongControl.frame","contract.json","ImportedBook.swift","SentenceAnchor.swift","ParserAnchorJoin.swift"}
    assert {p.name for p in fixture.iterdir()}==expected
    for n,h in {"ImportedBook.swift":"e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d","SentenceAnchor.swift":"097140e77f29583f7bd86ca62489f448beddae59","ParserAnchorJoin.swift":"f2b03c32f144fc5f218db42de8193a6364b33f1a"}.items():
        q=fixture/n; assert q.is_file() and not q.is_symlink() and blob(q.read_bytes())==h
    q=fixture/"ParserAnchorJoin.swift"; before=q.read_bytes()
    a=b"@main struct ParserAnchorJoin"; z=b"struct ParserAnchorJoin"
    assert before.count(a)==1
    after=before.replace(a,z,1)
    assert blob(after)=="b04c22e691983aa3c07b225d7c7700d41cb91383" and after.count(z)==1 and after.replace(z,a,1)==before
    for n,h in {"DOCXColdCompanion.swift":"fd65c83caaf73d42ec8eb689bcae991c466c04de","IsolatedRecordFile.swift":"4baee7a7f29efee4e31ff955d580f441688fb272"}.items():
        x=source/n; assert x.is_file() and not x.is_symlink()
        b=x.read_bytes(); assert blob(b)==h
        with (fixture/n).open("xb") as f: f.write(b)
    # Only a private generated test donor loses its @main attribute, not stock source.
    q.write_bytes(after)
    assert {p.name for p in fixture.iterdir()}==expected|{"DOCXColdCompanion.swift","IsolatedRecordFile.swift"}
    print("DOCX COLD COMPANION INPUTS VERIFIED")
if __name__=="__main__":main()
