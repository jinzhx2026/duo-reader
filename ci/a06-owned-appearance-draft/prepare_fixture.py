"""Generate a distinct owned-text appearance UI case in scratch only."""
import argparse,ast,hashlib,subprocess as sp
from pathlib import Path
BASE="b8d13731ef26871b412385d8c021d0c816edcc21"
HERE=Path(__file__).resolve().parent
PINS={
 "ci/d09/FilesRootTests.swift":"e8ec9338c4c210fe47fe383afc921001230d986f7a991cbebb0354e1de0449f0",
 "ci/duo-files-picker-draft/picker_prepare.py":"05e46975542b09d95505939fd88239ca1673d0bae415344f173a39bd461df7ec",
 "ci/share-persistence-draft/save_root.swift.txt":"02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0",
}
CASE="OwnedReadingAppearanceTests/testRealFilesTXTSharedAppearanceScope"
def pinned(repo,path):
    data=sp.check_output(["git","-C",str(repo),"show",BASE+":"+path])
    if hashlib.sha256(data).hexdigest()!=PINS[path]:raise RuntimeError("reviewed fixture source drift")
    return data.decode()
def once(body,old,new):
    if body.count(old)!=1:raise RuntimeError("fixture anchor drift")
    return body.replace(old,new,1)
def render(repo):
    body=pinned(repo,"ci/d09/FilesRootTests.swift")
    tree=ast.parse(pinned(repo,"ci/duo-files-picker-draft/picker_prepare.py"))
    nodes=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="READER_ROOT" for x in n.targets)]
    if len(nodes)!=1:raise RuntimeError("semantic helper drift")
    semantic=ast.literal_eval(nodes[0].value)
    donor=pinned(repo,"ci/share-persistence-draft/save_root.swift.txt")
    marker="    private func verifyOriginalSource("
    if donor.count(marker)!=1:raise RuntimeError("save helper drift")
    save=donor.split(marker,1)[0]
    start="    private func atRoot(";end="    private func document("
    if body.count(start)!=1 or body.count(end)!=1:raise RuntimeError("old root drift")
    prefix,tail=body.split(start,1);_,suffix=tail.split(end,1)
    body=prefix+semantic+save+end+suffix
    body=once(body,'        root(host, stage)','        guard readerRoot(host, stage) else { return }')
    body=once(body,'        root(donor, "save")','        guard saveRoot(donor) else { return }')
    body=once(body,"final class FilesRootTests: XCTestCase","final class OwnedReadingAppearanceTests: XCTestCase")
    body=once(body,"func testExportPickAndRead() throws","func testRealFilesTXTSharedAppearanceScope() throws")
    before='        ready(reader.buttons["volume-0"], "first-book", timeout: 60)\n'
    after='        mark("listen-enabled")\n'
    body=once(body,before,before+(HERE/"home-before.swift.txt").read_text())
    body=once(body,after,after+(HERE/"owned-after.swift.txt").read_text())
    return body
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,required=True)
    a=p.parse_args();print(render(a.repo),end="")
