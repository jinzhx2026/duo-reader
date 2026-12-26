"""Source-only isolated build preparation, no Xcode/simulator invocation."""
import hashlib,io,json,os,plistlib,re,subprocess,tarfile,types,uuid
from pathlib import Path

TREES={"DuoReader":"8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77",
       "Config":"31635d163fc451855eac1e77326705614c9f8878",
       "Share":"61fabad13dfece066b15583141b9cd2165f5cc26",
       "DuoReaderUITests":"94ea71ebeeb7c80da0c5053796b2222889d59a48"}
PINS={"project.yml":"2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82",
      "ci/knowledge-two-files-ui-draft/prepare.py":"8d7c5ccda407be4ce6704996f1baad7643106c7105d855f48605aea131f5159a",
      "ci/knowledge-two-files-ui-draft/KnowledgeRoute.swift.in":"03eab69774580995a1608a0fb41a8512ee75dbc34eb0d3752da44338e1cca6c8",
      "ci/knowledge-two-files-host-draft/host.py":"4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07",
      "ci/knowledge-two-files-host-draft/observer.py":"9cf8d68a7890c4f75d5e05933e8cfd7a1789be2b61cc576e11214d5cc4c57135",
      "ci/knowledge-two-files-draft/contract.py":"1b49c488103be794b3c559d0ebf300f6abe63b82ebc061f19203b27c2a98c91c"}
POST={"DuoReader/PersonalShelf.swift":"f638b0541fb5b7dd59b34128c4b6e260d4610aa4843460b149e548e18ff0f57c",
      "DuoReaderUITests/KnowledgeTwoFilesTests.swift":"e7e9a49c949baf77399da054a3c08fab681c95af5b758e140268000d1f97a4c8",
      "Donors/txt/Courier.swift":"1295ea46750d3e90e234308acd0b5da65ac4e2f0cd9344d02d133cb3d30d750a",
      "Donors/epub/Courier.swift":"e2a47a9ee2593091aa4096dbb3561528274b70b17cb5f2913298c1b4d2c274ae",
      "Donors/txt/project.yml":"b9e47b17b2c2ab41eb148d3c6384acd303f05a56c8ffc28514fefbe608ea502f",
      "Donors/epub/project.yml":"b189e28f2798f9cdc7990992d845981f37ebee99f4f147e174eb49b4ce4de76c",
      "Donors/epub/PocketOrbit.epub":"c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a"}
CASE="DuoReaderUITests/KnowledgeTwoFilesTests/testTwoFilesKnowledgeReturn"
BUNDLE="com.jin.duoreader"; RUNNER=BUNDLE+".uitests.xctrunner"
DONORS=("com.jin.knowledge.txtcourier","com.jin.knowledge.epubcourier")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return subprocess.check_output(["git","-C",str(repo),*args],timeout=120)
def pinned(repo,p,pin):
    path=repo/p
    need(path.is_file() and not path.is_symlink(),"unsafe source "+p)
    raw=path.read_bytes(); need(sha(raw)==pin,"input drift "+p)
    return raw
def module(repo,p):
    m=types.ModuleType("k2_"+Path(p).stem);m.__file__=str(repo/p)
    exec(compile(pinned(repo,p,PINS[p]),str(repo/p),"exec"),m.__dict__)
    return m
def source_rows(repo,commit=None):
    commit=commit or git(repo,"rev-parse","HEAD").decode().strip()
    need(re.fullmatch(r"[0-9a-f]{40}",commit) is not None,"exact commit required")
    for p,h in TREES.items():need(git(repo,"rev-parse",commit+":"+p).decode().strip()==h,"source tree drift "+p)
    need(not git(repo,"status","--porcelain","--",*TREES,"project.yml"),"dirty build inputs")
    for p,h in PINS.items():pinned(repo,p,h)
    data=git(repo,"archive","--format=tar",commit,*TREES,"project.yml")
    rows={}
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:") as tar:
        for member in tar:
            p=Path(member.name)
            need(not p.is_absolute() and ".." not in p.parts and p.parts[0] in {*TREES,"project.yml"},"archive escaped")
            if member.isdir():continue
            need(member.isfile() and member.name not in rows,"unexpected archive member")
            rows[member.name]=tar.extractfile(member).read()
    need(sha(rows["project.yml"])==PINS["project.yml"],"archived project drift")
    ui=module(repo,"ci/knowledge-two-files-ui-draft/prepare.py").generate(repo)
    observers=module(repo,"ci/knowledge-two-files-host-draft/observer.py").render(repo)
    need(set(ui)=={"KnowledgeTwoFilesTests.swift","txt/Courier.swift","txt/project.yml","epub/Courier.swift","epub/project.yml","epub/PocketOrbit.epub"},"route artifact scope")
    need(set(observers)=={"DuoReader/PersonalShelf.swift","txt/Courier.swift","epub/Courier.swift"},"observer scope")
    original=rows.copy()
    rows["DuoReader/PersonalShelf.swift"]=observers["DuoReader/PersonalShelf.swift"]
    rows["DuoReaderUITests/KnowledgeTwoFilesTests.swift"]=ui["KnowledgeTwoFilesTests.swift"]
    for key,raw in ui.items():
        if key=="KnowledgeTwoFilesTests.swift":continue
        rows["Donors/"+key]=observers.get(key,raw)
    delta={p for p,v in rows.items() if original.get(p)!=v}
    need(delta==set(POST) and all(sha(rows[p])==h for p,h in POST.items()),"diagnostic postimage scope/drift")
    return rows
def prepare(repo,dest):
    repo=Path(repo).resolve(); dest=Path(dest).resolve()
    need(not dest.exists() and not dest.is_relative_to(repo) and not repo.is_relative_to(dest),"fresh isolated build directory")
    commit=git(repo,"rev-parse","HEAD").decode().strip()
    rows=source_rows(repo,commit)
    dest.mkdir(mode=0o700,parents=False)
    for p,raw in rows.items():
        out=dest/p;out.parent.mkdir(parents=True,exist_ok=True)
        with out.open("xb") as f:f.write(raw)
    manifest={"sourceCommit":commit,"trees":TREES,"sourceSHA256":{p:sha(raw) for p,raw in sorted(rows.items())},"case":CASE,"scope":"diagnostic source only"}
    with (dest/"source-manifest.json").open("x") as f:json.dump(manifest,f,sort_keys=True)
    return manifest
def check_manifest(root,manifest):
    root=Path(root).resolve()
    rows=manifest["sourceSHA256"]
    for name,digest in rows.items():
        path=root/name
        need(path.is_relative_to(root) and path.resolve()==path and path.is_file() and sha(path.read_bytes())==digest,"prepared source drift "+name)
    for directory in TREES:
        found={str(path.relative_to(root)) for path in (root/directory).rglob("*") if path.is_file() or path.is_symlink()}
        need(found=={name for name in rows if name.startswith(directory+"/")},"unexpected build source "+directory)
    need(all(not (root/key/"project.yml").is_symlink() for key in ("Donors/txt","Donors/epub")),"unexpected donor source")
def test_identity(paths,plan,root):
    plugin=paths[RUNNER]/"PlugIns/DuoReaderUITests.xctest"
    executable=bundle_executable(plugin,BUNDLE+".uitests",root)
    return executable,{"xctestPluginSHA256":sha(executable.read_bytes()),"xctestrunSHA256":sha(plan.read_bytes())}
def build_commands(root,udid):
    need(str(uuid.UUID(udid)).upper()==udid,"canonical native UDID required")
    args=["-destination","platform=iOS Simulator,id="+udid,"-configuration","Debug","IPHONEOS_DEPLOYMENT_TARGET=27.3","CODE_SIGNING_ALLOWED=YES","CODE_SIGN_IDENTITY=-","ARCHS=arm64","ONLY_ACTIVE_ARCH=YES"]
    return [(root/key,["xcodegen","generate"]) for key in ("Donors/txt","Donors/epub",".")] + [
        (root/key,["xcodebuild","build","-quiet","-project","OrbitCourier.xcodeproj","-scheme","OrbitCourier","-derivedDataPath","donor-build",*args]) for key in ("Donors/txt","Donors/epub")] + [
        (root,["xcodebuild","build-for-testing","-quiet","-project","DuoReader.xcodeproj","-scheme","DuoReader","-derivedDataPath","build",*args])]
def bundle_executable(app,bundle,root):
    need(app.is_dir() and app.resolve()==app and app.is_relative_to(root),"unsafe app bundle")
    p=app/"Info.plist";need(p.is_file() and not p.is_symlink(),"missing app plist")
    info=plistlib.loads(p.read_bytes());need(info.get("CFBundleIdentifier")==bundle,"bundle ID mismatch")
    exe=info["CFBundleExecutable"];need(type(exe) is str and Path(exe).name==exe,"invalid executable name")
    p=app/exe;need(p.is_file() and p.resolve()==p and 0<p.stat().st_size<256<<20,"invalid binary")
    return p
def artifacts(root):
    root=Path(root).resolve(); product=root/"build/Build/Products"; debug=product/"Debug-iphonesimulator"
    paths={BUNDLE:debug/"DuoReader.app",RUNNER:debug/"DuoReaderUITests-Runner.app"}
    for key,b in zip(("txt","epub"),DONORS):paths[b]=root/"Donors"/key/"donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app"
    executables={b:bundle_executable(p,b,root) for b,p in paths.items()}
    plans=list(product.glob("*.xctestrun"))
    need(len(plans)==1 and plans[0].name=="DuoReader_iphonesimulator27.3-arm64.xctestrun" and plans[0].resolve()==plans[0],"unexpected test plan")
    obj=plistlib.loads(plans[0].read_bytes())
    if "TestConfigurations" in obj:
        configs=[c for c in obj["TestConfigurations"] if c.get("IsEnabled",True)]
        need(len(configs)==1,"ambiguous test configurations");targets=configs[0]["TestTargets"]
    else:targets=[v for k,v in obj.items() if not k.startswith("__") and isinstance(v,dict)]
    need(len(targets)==1,"ambiguous test target")
    t=targets[0]
    def expand(raw,host=None):
        need(type(raw) is str and raw,"missing xctestrun path")
        raw=raw.replace("__TESTROOT__",str(product))
        if host is not None:raw=raw.replace("__TESTHOST__",str(host))
        p=Path(raw);need(p.is_absolute() and p.resolve()==p and p.is_relative_to(product),"unresolved/escaped test reference")
        return p
    testhost=expand(t.get("TestHostPath"))
    need(testhost==paths[RUNNER] or testhost==executables[RUNNER],"wrong runner path")
    need(expand(t.get("UITargetAppPath"))==paths[BUNDLE],"wrong target app")
    plugin=expand(t.get("TestBundlePath"),paths[RUNNER])
    need(plugin==paths[RUNNER]/"PlugIns/DuoReaderUITests.xctest" and plugin.is_dir(),"wrong test plugin")
    # No test/target command line injection or app arguments from xctestrun.
    for key in ("CommandLineArguments","UITargetAppCommandLineArguments"):
        need(t.get(key) in (None,[]),"unexpected launch arguments")
    return paths,executables,plans[0],{b:sha(p.read_bytes()) for b,p in executables.items()}
