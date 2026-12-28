"""Exact first-import candidate + real Files XCTest/observer source rendering."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import subprocess as sp
HERE=Path(__file__).resolve().parent
FREEZE="9347fc952829bc1a414d209da03b7a67b6cb7435"
TREE="13560ec1748ad806d40bc9d1061ea66d18d8e7f1"
FORMAL="1cede001a6f0767e31b81f4980e47b206ff31c60"
SOURCE="ci/d04-first-import-collision-draft/check.py"
SOURCE_SHA="1ee3236dea3942190421a4e98a0be4fbcddc887042946a437943e6c45e7e8e79"
MAP="893323a916cec7d566d4cad83d0a3c2321c8fb0589121401af88ec361f08d20f"
LIB="DuoReader/LibraryView.swift"
LIB_SHA="dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc"
TEST="DuoReaderUITests/D04FirstImportFilesTests.swift"
POST_MAP="b3227fd8899629178b2c0d1e01a654d697885ee9a21bd8135cfebd3ead96c6d3"
POST={LIB:"37bf622e38a71a60055ea5478c297060bd040763fdb59c3eab72ed8628b16f50",
      TEST:"cc348ce135ff1e31d9c56b64fb18a59c04edfe1d484e4cfce6e5d13acbb34e52",
      "Donor/Courier.swift":"0f705f6752d081a98c3d97a6fde3cc76b29faf4ceddce1c034eab147e2bf0ea1",
      "Donor/project.yml":"eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157"}
PINS={
 "ci/txt-passage-d09/FilesPassageTests.swift":"93822b946c6419ecfee5a75bee1c1c96ffbca853274b6127eba1011bb46fc9ac",
 "ci/duo-files-picker-draft/picker_prepare.py":"05e46975542b09d95505939fd88239ca1673d0bae415344f173a39bd461df7ec",
 "ci/share-persistence-draft/save_root.swift.txt":"02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0",
 "ci/d09/Donor/Courier.swift":"e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0",
 "ci/d09/Donor/project.yml":"eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157",
 SOURCE:SOURCE_SHA}
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def once(t,a,b):
    need(t.count(a)==1,"exact source anchor");return t.replace(a,b,1)
def render(repo):
    repo=Path(repo).resolve();ref=git(repo,"rev-parse","HEAD").decode().strip()
    need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact source freeze tree")
    git(repo,"merge-base","--is-ancestor",FREEZE,ref)
    need(not git(repo,"diff","--name-only",FORMAL,ref,"--","DuoReader","DuoReaderUITests","Config","Share","project.yml"),"formal scope")
    src={}
    for p,h in PINS.items():
        raw=(repo/p).read_bytes();need(sha(raw)==h and raw==git(repo,"show",FREEZE+":"+p)==git(repo,"show",ref+":"+p),"exact source pin")
        src[p]=raw
    c=runpy.run_path(str(repo/SOURCE),run_name="d04_first_native_exact")
    changed=c["candidate"](c["reconstruct"](repo))
    need(len(changed)==36 and mapsha({n:sha(b) for n,b in changed.items()})==MAP and sha(changed[LIB])==LIB_SHA,"exact ordered 36")
    prefix=src["ci/txt-passage-d09/FilesPassageTests.swift"].decode().split("    private func atRoot(",1)[0]
    prefix=once(prefix,"final class FilesRootTests: XCTestCase","final class D04FirstImportFilesTests: XCTestCase")
    prefix=once(prefix,'print("D09", stage, Date().timeIntervalSince1970)','print("D04-FIRST-IMPORT", stage, Date().timeIntervalSince1970)')
    tree=ast.parse(src["ci/duo-files-picker-draft/picker_prepare.py"])
    vals=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="READER_ROOT" for t in n.targets)]
    need(len(vals)==1,"exact reader picker root");helpers=ast.literal_eval(vals[0].value)
    save=src["ci/share-persistence-draft/save_root.swift.txt"].decode().split("    private func verifyOriginalSource(",1)[0]
    route=(HERE/"Route.swift.in").read_text();trace=(HERE/"Trace.swift.in").read_text()
    library=changed[LIB].decode()
    anchor="                collection.receive(urls)"
    added='''                #if DEBUG && targetEnvironment(simulator)
                let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "OrbitHarbor.txt"
                D04OrphanFilesTrace.record("select", matched ? "OrbitHarbor.txt" : "-", "-")
                #endif
'''
    library=once(library,anchor,added+anchor)+trace
    donor=src["ci/d09/Donor/Courier.swift"].decode()
    donor=once(donor,"import UIKit\n","import UIKit\n#if DEBUG && targetEnvironment(simulator)\nimport CryptoKit\n#endif\n")
    anchor='                parent.finish(url.standardizedFileURL != source.standardizedFileURL ? "saved" : "not-exported")'
    added='''                #if DEBUG && targetEnvironment(simulator)
                if url.standardizedFileURL != source.standardizedFileURL {
                    let digest = SHA256.hash(data: payload).map { String(format: "%02x", $0) }.joined()
                    D04OrphanFilesTrace.record("export", filename, digest)
                }
                #endif
'''
    donor=once(donor,anchor,added+anchor)+trace
    result=dict(changed);result[LIB]=library.encode();result[TEST]=(prefix+helpers+save+route).encode()
    donors={"Donor/Courier.swift":donor.encode(),"Donor/project.yml":src["ci/d09/Donor/project.yml"]}
    need(len(result)==37 and mapsha({n:sha(v) for n,v in result.items()})==POST_MAP,"exact diagnostic37 postimage")
    need({n:sha(v) for n,v in {LIB:result[LIB],TEST:result[TEST],**donors}.items()}==POST,"exact render outputs")
    return result,donors
