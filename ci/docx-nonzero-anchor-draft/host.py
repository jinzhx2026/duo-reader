"""Actual Mac host parser/staging probe. No simulator, app seed or live workflow."""
import argparse, os, platform, subprocess as sp, tempfile
from pathlib import Path
import prepare as p
import collect as c
import fixture as f
ZIP="02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0"
def run(cmd,timeout,cwd=None,stdout=None):
    return sp.run(cmd,cwd=cwd,stdout=stdout,check=True,timeout=timeout)
def host(root,report):
    root=Path(root).resolve();report=Path(report).resolve()
    p.need(platform.system()=="Darwin","real macOS required; Linux cannot establish native parser")
    p.need(os.environ.get("DEVELOPER_DIR")=="/Applications/Xcode_27.3.app/Contents/Developer","exact Xcode path")
    v=sp.check_output(["xcodebuild","-version"],text=True,timeout=30).splitlines()
    p.need(v==["Xcode 27.3","Build version 27C47"],"exact Xcode build")
    for name in ("DuoReader/ImportedBook.swift","Config/Inbox.swift",p.HERE+"/main.swift"):
        p.read(root,name,p.PINS[name])
    raw=f.build(f.original(root));p.need(f.sha(raw)==f.DIGEST,"fixture drift")
    p.need(not report.exists() and not report.is_symlink(),"fresh parser report required")
    with tempfile.TemporaryDirectory(prefix="docx-anchor-host-") as tmp:
        t=Path(tmp);file=t/f.NAME;file.write_bytes(raw)
        z=t/"zip";z.mkdir();run(["git","-C",str(z),"init","-q"],30)
        run(["git","-C",str(z),"-c","credential.helper=","fetch","-q","--no-tags","--depth=1","https://github.com/weichsel/ZIPFoundation.git",ZIP],120)
        p.need(sp.check_output(["git","-C",str(z),"rev-parse","FETCH_HEAD"],text=True,timeout=30).strip()==ZIP,"ZIPFoundation source pin")
        run(["git","-C",str(z),"checkout","-q","--detach","FETCH_HEAD"],30)
        sources=sorted((z/"Sources/ZIPFoundation").glob("*.swift"))
        p.need(bool(sources) and all(x.is_file() and not x.is_symlink() for x in sources),"unsupported ZIPFoundation source")
        lib=t/"lib";lib.mkdir()
        sdk=sp.check_output(["xcrun","--sdk","macosx","--show-sdk-path"],text=True,timeout=30).strip()
        p.need(Path(sdk).is_dir(),"macOS SDK unavailable")
        run(["xcrun","--sdk","macosx","swiftc","-sdk",sdk,"-O","-parse-as-library","-module-name","ZIPFoundation","-emit-library","-emit-module","-emit-module-path",str(lib/"ZIPFoundation.swiftmodule"),*map(str,sources),"-o",str(lib/"libZIPFoundation.dylib")],300)
        binary=t/"probe"
        run(["xcrun","--sdk","macosx","swiftc","-sdk",sdk,"-I",str(lib),"-L",str(lib),"-lZIPFoundation","-Xlinker","-rpath","-Xlinker",str(lib),str(root/"DuoReader/ImportedBook.swift"),str(root/"Config/Inbox.swift"),str(root/p.HERE/"main.swift"),"-o",str(binary)],300)
        result=t/"report.json"
        with result.open("xb") as out:run([str(binary),str(file),str(t/"stage")],120,stdout=out)
        # Full exact independent schema check on actual host output before
        # carrying it forward into the later native evidence contract.
        c.parser_report(result,raw)
        p.need(file.read_bytes()==raw,"host changed generated fixture")
        with report.open("xb") as out:out.write(result.read_bytes())
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--report",required=True,type=Path)
    host(Path.cwd(),a.parse_args().report)
