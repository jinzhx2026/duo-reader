"""Render dormant test source plus two independent real Files donor projects.
No build, installation, app data, workflow, host, signing or dispatch.
"""
import ast
import hashlib
from pathlib import Path
import runpy
import sys
import subprocess

PRODUCT = "8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77"
PINS = {
"ci/txt-passage-d09/FilesPassageTests.swift":"93822b946c6419ecfee5a75bee1c1c96ffbca853274b6127eba1011bb46fc9ac",
"ci/duo-files-picker-draft/picker_prepare.py":"05e46975542b09d95505939fd88239ca1673d0bae415344f173a39bd461df7ec",
"ci/share-persistence-draft/save_root.swift.txt":"02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0",
"ci/d09/Donor/Courier.swift":"e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0",
"ci/d09/Donor/project.yml":"eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157",
"ci/epub-d09/Courier.swift":"1057514e8ae62fd94c7deec1794ccd7d3ca63cab8dd3c81ee49fe6394e50910a",
"ci/epub-d09/project.yml":"6c6503910d3f3c932f6febb590b46b244448af18b63b659c88737d3d5113d13a",
"ci/epub-d09/build_fixture.py":"dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567",
}
def require(ok, msg):
    if not ok: raise ValueError(msg)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def files(repo):
    require(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD:DuoReader"],text=True).strip()==PRODUCT,"formal product tree drift")
    require(not subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--","DuoReader"],text=True).strip(),"dirty product source")
    src = {}
    for name,pin in PINS.items():
        p=repo/name
        require(p.is_file() and not p.is_symlink(),"missing pinned input "+name)
        src[name]=p.read_bytes()
        require(sha(src[name])==pin,"input drift "+name)
    return src
def generate(repo):
    src=files(repo)
    prefix=src["ci/txt-passage-d09/FilesPassageTests.swift"].decode().split("    private func atRoot(",1)[0]
    require(prefix.count("final class FilesRootTests: XCTestCase")==1,"class anchor")
    prefix=prefix.replace("final class FilesRootTests: XCTestCase","final class KnowledgeTwoFilesTests: XCTestCase")
    tree=ast.parse(src["ci/duo-files-picker-draft/picker_prepare.py"].decode())
    entries=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="READER_ROOT" for t in n.targets)]
    require(len(entries)==1,"root helper anchor")
    root=ast.literal_eval(entries[0].value)
    saver=src["ci/share-persistence-draft/save_root.swift.txt"].decode()
    route=(Path(__file__).parent/"KnowledgeRoute.swift.in").read_text()
    out={"KnowledgeTwoFilesTests.swift":(prefix+root+saver+route).encode()}
    for key, base in [("txt","ci/d09/Donor"),("epub","ci/epub-d09")]:
        out[key+"/Courier.swift"]=src[base+"/Courier.swift"]
        project=src[base+"/project.yml"]
        old=b"PRODUCT_BUNDLE_IDENTIFIER: com.jin.orbitcourier"
        require(project.count(old)==1,"donor bundle id drift")
        out[key+"/project.yml"]=project.replace(old,("PRODUCT_BUNDLE_IDENTIFIER: com.jin.knowledge."+key+"courier").encode())
    fixture=runpy.run_path(str(repo/"ci/epub-d09/build_fixture.py"))["build"]()
    out["epub/PocketOrbit.epub"]=fixture
    return out
def main():
    repo, dest=map(Path,sys.argv[1:])
    repo=repo.resolve(); dest=dest.resolve()
    require(not dest.exists() and repo not in dest.parents,"new isolated output directory required")
    rows=generate(repo)
    dest.mkdir(parents=False)
    for name, raw in rows.items():
        path=dest/name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(raw)
        print(sha(raw),name)
if __name__=="__main__": main()
