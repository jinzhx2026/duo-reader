import ast
from pathlib import Path
import runpy
import sys
import tempfile

base=Path(__file__).resolve().parent
s=(base/"compile.py").read_text()
ns=runpy.run_path(str(base/"compile.py"))
parsed=ast.parse(s)
assert ns["OVERALL"]==2100
assert s.count('"build"')==1 and all(word not in s for word in ("build-for-testing","simctl","codesign","resolvePackageDependencies"))
for x in ('"CODE_SIGNING_ALLOWED=NO"', '"CODE_SIGNING_REQUIRED=NO"',
          'GIT_ALLOW_PROTOCOL="file"', "1200+120+20", '"-disableAutomaticPackageResolution"'):
    assert s.count(x)==1
with tempfile.TemporaryDirectory() as work:
    d=Path(work).resolve(); root=d/"root"; derived=d/"derived"
    src=root/"DuoReader/SpreadReader.swift"; share=root/"Share/ShareViewController.swift"
    for p in (src,share):
        p.parent.mkdir(parents=True); p.write_text("synthetic source")
    for target,value in [("DuoReader",src),("BookShare",share)]:
        p=derived/f"Build/Intermediates.noindex/Fixture/{target}.build/Objects-normal/arm64/{target}.SwiftFileList"
        p.parent.mkdir(parents=True); p.write_text(str(value)+"\n")
    sl=p
    for name in ("DuoReader","PlugIns/BookShare.appex/BookShare"):
        p=derived/"Build/Products/Debug-iphonesimulator/DuoReader.app"/name
        p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b"synthetic-not-Apple-output")
    assert len(ns["audit"](derived,root))==2
    sl.write_text(str(share)+"\n"+str(src)+"\n")
    try: ns["audit"](derived,root)
    except RuntimeError: pass
    else: raise AssertionError("App source in Share unexpectedly accepted")
print("E02_COMPILE_INERT_BOUNDS_AND_FILELIST_NEGATIVES_OK")
