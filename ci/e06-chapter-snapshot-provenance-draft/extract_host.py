"""Extract actual source types from exactly prepared products, never a shadow model."""
import argparse,hashlib,json,re
from pathlib import Path
PINS={
 "DuoReader/PersonalShelf.swift":"07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8",
 "DuoReader/ChapterSnapshotProvenance.swift":"8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983",
 "DuoReader/ImportedBook.swift":"160c170de3b04af29d4973af9b025677ac737a592aae5028678f635f21d44e03",
 "DuoReader/EPUBChapterProvenance.swift":"7039d013e44bb8f8a54ff85a496ddf409084911c79c4681b885dd88764e94f1b",
 "DuoReader/CollectionPassages.swift":"6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0",
 "DuoReader/ReadingRecord.swift":"fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6",
 "DuoReader/ReadingWindow.swift":"a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def actual(root,p):
    file=root/p
    need(file.is_file() and not file.is_symlink() and file.stat().st_nlink==1,"unsafe source")
    raw=file.read_bytes();need(sha(raw)==PINS[p],"prepared exact source drift "+p);return raw
def render(root):
    root=Path(root)
    shelf=actual(root,"DuoReader/PersonalShelf.swift").decode()
    start="struct VolumeSnapshot: Sendable {"
    end="\n// Begin visible reading"
    need(shelf.count(start)==shelf.count(end)==1,"exact VolumeSnapshot anchors")
    snapshot=start+shelf.split(start,1)[1].split(end,1)[0]
    need(snapshot.endswith("}\n") and "struct VolumeText" not in snapshot,"exact snapshot extraction")
    passages=actual(root,"DuoReader/CollectionPassages.swift").decode()
    a="    struct Source: Equatable, Sendable {"
    b="\n\n    // Process-local only."
    need(passages.count(a)==passages.count(b)==1,"exact actual Source declaration anchors")
    source=a+passages.split(a,1)[1].split(b,1)[0]
    need(source.endswith("    }") and "private struct Stamp" not in source,"exact Source extraction")
    result={"VolumeSnapshot.swift":("import Foundation\nimport CryptoKit\n\n"+snapshot).encode(),
            "CollectionPassagesSource.swift":("import Foundation\n\nactor CollectionPassages {\n"+source+"\n}\n").encode()}
    for p in ("DuoReader/ChapterSnapshotProvenance.swift","DuoReader/ImportedBook.swift","DuoReader/EPUBChapterProvenance.swift","DuoReader/ReadingRecord.swift","DuoReader/ReadingWindow.swift"):
        result[Path(p).name]=actual(root,p)
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--extract-only",type=Path,required=True);a=p.parse_args()
    values=render(a.repo);out=a.extract_only
    out.mkdir(mode=0o700)
    for n,b in values.items():
        with (out/n).open("xb") as f:f.write(b)
    print(json.dumps({n:sha(b) for n,b in sorted(values.items())},sort_keys=True))
