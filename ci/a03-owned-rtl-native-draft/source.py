"""Dormant source-bounded imported RTL fixture. No native action or product merge."""
import argparse,hashlib,importlib.util,json,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/a03-owned-rtl-native-draft"
BASE="7c36343c3d39267d6c605fa9ceb74d2f65502483";TREE="4d33339dd0dbc10c1084f0c51997e6ed6818928c"
COMBINED="ci/combined35-compile-draft/check.py";MANIFEST="ci/combined35-compile-draft/manifest.json"
A06="ci/a06-owned-cold-native-draft/source.py";A06_TEST="ci/a06-owned-cold-native-draft/OwnedReadingAppearanceColdTests.swift"
GEOMETRY="ci/a03-geometry-native-draft/fixture.patch"
HINGE="DuoReader/HingeBookWindow.swift";LIBRARY="DuoReader/LibraryView.swift";SHELF="DuoReader/PersonalShelf.swift"
TEST="DuoReaderUITests/A03OwnedRTLTests.swift"
CASE="DuoReaderUITests/A03OwnedRTLTests/testActualFilesOwnedRTLToolbar"
MANIFEST_SHA="5df16240b51423e1ab5a7a9b1b67d12ef811e7d504075fe2ce06195d96589754"
PREFERENCE_CALLBACK="Library/Application Support/a06-files-observed"
PINS={COMBINED:"86581f0944f1df87f21260de91ebacf4caf3f8567a80ab040765daa52592c73a",MANIFEST:"5cb0ba4cec2546ba3c44471f2588cb10f8329af4e5c445fe1ef2e8c49f9af261",A06:"094ceb811d5030a6ec314759fb395e96054c5aec451126511013919676374da5",A06_TEST:"966f35890c70c2c0e5177de361b86840515fdb3c03f4b5d63d9857b54f95cff2",GEOMETRY:"d6ed64c249ef3484a40d8426e051d74fa8017061487c05008035a3824e7dcec1",HINGE:"8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b",LIBRARY:"34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1"}
SHELF_POST="088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=60)
def blob(root,ref,p):return git(root,"show",ref+":"+p)
def source(root,ref,p,h):
    f=root/p;raw=blob(root,ref,p)
    need(f.is_file() and not f.is_symlink() and f.stat().st_nlink==1 and sha(f.read_bytes())==sha(raw)==h,"exact source drift "+p)
    return raw
def module(root,ref,p,h,name):
    source(root,ref,p,h);spec=importlib.util.spec_from_file_location(name,root/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def once(s,a,b):
    need(s.count(a)==1,"exact fixture anchor drift "+a[:50]);return s.replace(a,b,1)
def render_test(original,helpers,tail):
    s=original.decode()
    s=once(s,"final class OwnedReadingAppearanceTests","final class A03OwnedRTLTests")
    s=once(s,"    func testRealFilesTXTSharedAppearanceCold() throws {",helpers.decode()+"    func testActualFilesOwnedRTLToolbar() throws {")
    s=once(s,'        try signal("02-import", "start")\n        reader.launch()','        try signal("02-import", "start")\n        reader.launchArguments = ["-a03OwnedRTLFixture"]\n        reader.launch()')
    a="        // Insert only into a new reviewed real donor/Files route"
    b='        tap(reader.buttons["personal-shelf"], "inventory")'
    need(s.count(a)==s.count(b)==1,"exact A06 home settings removal boundary")
    s=s[:s.index(a)]+s[s.index(b):]
    end='        tap(owned, "read")'
    need(s.count(end)==1,"exact imported reader entry")
    return (s[:s.index(end)]+tail.decode()).encode()
def render_geometry(raw,patch,g):
    with tempfile.TemporaryDirectory(prefix="a03-owned-geometry-") as t:
        root=Path(t);path=root/HINGE;path.parent.mkdir();path.write_bytes(raw);path.chmod(0o644)
        pf=root/"fixture.patch";pf.write_bytes(patch)
        # Exact previously reviewed simulator geometry patch, only one path.
        names={x.split(b"\t",2)[2].decode() for x in g.git(root,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
        need(names=={HINGE},"exact geometry source path")
        g.git(root,"apply","--check","--whitespace=error",str(pf));g.git(root,"apply","--whitespace=error",str(pf))
        s=path.read_text()
    s=once(s,'contains("-a03GeometryFixture")','contains("-a03OwnedRTLFixture")')
    s=once(s,'            let args = ProcessInfo.processInfo.arguments\n            let fold = args.contains("-a03AsymmetricFold")\n            let rtl = args.contains("-a03RTL")','            let fold = false\n            let rtl = true')
    for old,new in (("a03-fixture-left","a03-owned-fixture-left"),("a03-fixture-right","a03-owned-fixture-right"),("a03-fixture-direction","a03-owned-fixture-direction"),("a03-host-too-small","a03-owned-host-too-small"),('source: "a03Fixture"','source: "a03OwnedFixture"')):
        s=once(s,old,new)
    return s.encode()
def prepare_maps(root,ref,fixture,helpers,tail):
    git(root,"merge-base","--is-ancestor",BASE,ref)
    need(git(root,"show","-s","--format=%T",BASE).decode().strip()==TREE,"reviewed source anchor tree")
    for p,h in PINS.items():need(sha(blob(root,BASE,p))==h,"reviewed frozen input drift "+p);source(root,ref,p,h)
    c=module(root,ref,COMBINED,PINS[COMBINED],"a03_owned_combined35")
    third,prior,old,base,m,g,first=c.load(root,ref)
    a06=module(root,ref,A06,PINS[A06],"reviewed_a06_observer")
    initial,final=base.reconstruct(root,ref,fixture_bytes=False)
    need(initial==m["initial"] and {n:sha(v) for n,v in final.items()}==m["final"] and len(final)==35,"exact combined35 map")
    need(sha(final[SHELF])==SHELF_POST and final[SHELF].count(b".offset(x: region.logicalOffset(rightToLeft: direction == .rightToLeft))")==2,"exact corrected imported product calls")
    need(all(n not in final for n in (HINGE,LIBRARY,TEST)) and g.blob(root,ref,TEST,True) is None,"distinct geometry/observer/test output")
    expected=render_test(blob(root,ref,A06_TEST),helpers,tail);need(fixture==expected,"exact generated native XCTest")
    geometry=render_geometry(blob(root,ref,HINGE),blob(root,ref,GEOMETRY),g)
    # Reuse exact read-only A06 import observation, with new test name only.
    observed=a06.instrument(final,fixture,blob(root,ref,LIBRARY))
    need(set(observed)-set(final)=={LIBRARY,a06.TEST_PATH} and observed[a06.TEST_PATH]==fixture,"exact passive observer scope")
    observed.pop(a06.TEST_PATH);observed[TEST]=fixture;observed[HINGE]=geometry
    initial.update({HINGE:PINS[HINGE],LIBRARY:PINS[LIBRARY],TEST:None})
    need(len(initial)==len(observed)==38 and all(observed[n]==v for n,v in final.items() if n!=SHELF),"only observer plus three test paths")
    # Same two corrected call sites after passive picker markers.
    need(observed[SHELF].count(b".offset(x: region.logicalOffset(rightToLeft: direction == .rightToLeft))")==2,"corrected imported calls preserved")
    return old,g,first,initial,observed
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare"));p.add_argument("--ref",required=True);a=p.parse_args();root=Path.cwd()
    d=root/DIR;raws={n:(d/n).read_bytes() for n in ("A03OwnedRTLTests.swift","OwnedRTLHelpers.swift.in","OwnedRTLTail.swift.in")}
    for n,raw in raws.items():source(root,a.ref,DIR+"/"+n,sha(raw))
    old,g,first,initial,final=prepare_maps(root,a.ref,raws["A03OwnedRTLTests.swift"],raws["OwnedRTLHelpers.swift.in"],raws["OwnedRTLTail.swift.in"])
    manifest=json.loads(source(root,a.ref,DIR+"/manifest.json",MANIFEST_SHA))
    need(manifest=={"case":CASE,"initial":initial,"final":{n:sha(v) for n,v in final.items()},"fixture":sha(raws["A03OwnedRTLTests.swift"]),"helpers":sha(raws["OwnedRTLHelpers.swift.in"]),"tail":sha(raws["OwnedRTLTail.swift.in"])},"exact fixture manifest")
    if a.mode=="prepare":
        class Overlay:
            def reconstruct(self,rr,rf):return initial,final
        old.prepare(root,a.ref,Overlay(),g)
    print("A03_OWNED_RTL_SOURCE_ONLY_"+a.mode.upper()+" OK",flush=True)
if __name__=="__main__":main()
