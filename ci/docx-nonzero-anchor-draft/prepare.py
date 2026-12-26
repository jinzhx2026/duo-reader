"""Exact disposable DOCX anchor source preparation. No native execution."""
import argparse, pathlib, subprocess as sp, tempfile, sys, json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/"ci/d09"))
import d09
import fixture as f
import source as s
HERE="ci/docx-nonzero-anchor-draft"
SHELF="DuoReader/PersonalShelf.swift"; LIB="DuoReader/LibraryView.swift"
PATCH="ci/epub-resume/position.patch"
PINS={
 PATCH:"63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2",
 LIB:"34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1",
 "DuoReader/ImportedBook.swift":"b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f",
 "Config/Inbox.swift":"c11e77d3ce51188c86ffce43358a404d9793eaab15be811c7998fc3278f4a0c7",
 "ci/phone_decode.swift":"b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5",
 "ci/record_shelf76.py":"ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
 HERE+"/main.swift":"22d163552788c66e82c1727d623422c8cbf4cf8b0678326ea29fed69a9f1319f",
}
OUT={'DuoReader/PersonalShelf.swift': '5511816859a05c3d3ef3e67c2b2fd87753b185b43848d136f4da2564ff4a7396', 'DuoReader/LibraryView.swift': '060edcdeb5716428df64de70687989728685b077d745acf020f97697f88ba7bf', 'DuoReaderUITests/DOCXRootTests.swift': '00ee96167b7fc81157d36001e435b03fa5fb2218e94de9192dc5ff8492ee6eab', 'ci/d09/Donor/Courier.swift': '60d493aaa690f605f050d9344b79cee917ea82fbc6da61d27ded749a4a952858', 'ci/d09/Donor/project.yml': '122f963dcc10e68ae1f012b0bb251dbba29ead5588abe90ce6bb269d71506160', 'ci/d09/Donor/HarborAnchor.docx': 'f25eba022b3545150b0073cd4c1b92a0b8ec857fd103dbc584af3271de551898', 'ci/phone_decode.swift': '8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5', 'ci/record_shelf76.py': 'e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02'}
def need(ok,why):d09.require(ok,why)
def read(root,name,want):
    raw=d09.evidence_file(root/name,8<<20)
    need(f.sha(raw)==want,"pinned source drift "+name)
    return raw
def patch_shelf(root):
    base=read(root,SHELF,s.BASE);patch=read(root,PATCH,PINS[PATCH])
    with tempfile.TemporaryDirectory() as t:
        folder=Path(t);target=folder/SHELF;target.parent.mkdir();target.write_bytes(base)
        file=folder/"position.patch";file.write_bytes(patch)
        need(sp.check_output(["git","-C",t,"apply","--numstat","-z",str(file)])==b"71\t41\tDuoReader/PersonalShelf.swift\0","patch scope")
        sp.run(["git","-C",t,"apply","--check","--whitespace=error",str(file)],check=True)
        sp.run(["git","-C",t,"apply","--whitespace=error",str(file)],check=True)
        actual=target.read_bytes()
    need(f.sha(actual)==s.POST,"pure position postimage drift")
    return actual
def marker(body,statement,name):
    indent=statement[:len(statement)-len(statement.lstrip())]
    return s.once(body,statement,statement+"\n"+indent+'try? Data([1]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-'+name+'"), options: .atomic)')
def outputs(root):
    root=Path(root).resolve()
    d09.verify_combined(root)
    for name,want in PINS.items():read(root,name,want)
    raw=f.build(f.original(root))
    need(f.sha(raw)==f.DIGEST,"fixture derivative drift")
    shelf=s.observe(patch_shelf(root))
    lib=read(root,LIB,PINS[LIB]).decode()
    lib=marker(lib,"                localPickerOpen = true","handoff")
    shelf=marker(shelf,"        picker.delegate = context.coordinator","created")
    shelf=marker(shelf,"            resolve(nil)","cancelled")
    lib=marker(lib,"            // Includes a swipe dismissal without a document-picker delegate call.","dismissed")
    statement="                collection.receive(urls)"
    lib=s.once(lib,statement,statement+'''
                let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "HarborAnchor.docx"
                let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-selected")
                try? Data((matched ? "single-match" : "other").utf8).write(to: marker, options: .atomic)''')
    src=s.sources(root)
    dec=read(root,"ci/phone_decode.swift",PINS["ci/phone_decode.swift"]).decode()
    dec=s.once(dec,'["01-categories", "02-tools"]',json.dumps(d09.CLIPS))
    dec=s.once(dec,"kCVPixelFormatType_32BGRA","kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange")
    rec=read(root,"ci/record_shelf76.py",PINS["ci/record_shelf76.py"]).decode()
    a='event(name, "request", display=screen, runner=float(start.read_text()))'
    rec=s.once(rec,a,'event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))')
    rec=s.once(rec,'"--codec=h264"','"--codec=hevc"')
    return {SHELF:shelf.encode(),LIB:lib.encode(),
            "DuoReaderUITests/DOCXRootTests.swift":src["DOCXRootTests.swift"].encode(),
            "ci/d09/Donor/Courier.swift":src["Courier.swift"].encode(),
            "ci/d09/Donor/project.yml":src["project.yml"].encode(),
            "ci/d09/Donor/HarborAnchor.docx":raw,
            "ci/phone_decode.swift":dec.encode(),"ci/record_shelf76.py":rec.encode()}
def prepare(root):
    root=Path(root).resolve()
    need(sp.run(["git","-C",str(root),"symbolic-ref","-q","HEAD"],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==1,"need detached disposable checkout")
    need(not sp.check_output(["git","-C",str(root),"status","--short","--untracked-files=all"]),"need clean disposable checkout")
    data=outputs(root)
    need({k:f.sha(v) for k,v in data.items()}==OUT,"prepared outputs drift")
    for name in ("DuoReaderUITests/DOCXRootTests.swift","ci/d09/Donor/HarborAnchor.docx"):
        need(d09.absent(root/name),"new output already exists")
    for name,value in data.items():
        path=root/name
        need(not path.is_symlink() and not path.parent.is_symlink(),"unsafe output")
        path.write_bytes(value)
    need({name:f.sha(d09.evidence_file(root/name,8<<20)) for name in data}==OUT,"prepared write drift")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--disposable",action="store_true",required=True)
    a=p.parse_args();prepare(Path.cwd())
