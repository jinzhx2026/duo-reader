"""Copy one reviewed XCTest source to a clean disposable checkout; no native run."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
BASE="466f14c8b6797588f83234f1830b2b4a3c2efa52"
REQUESTED="0c39a0b15786606d7b10b4baec3dede026a048c9"
FORMAL="1cede001a6f0767e31b81f4980e47b206ff31c60"
CASE="DuoReaderUITests/AtlasFoldTests/testAtlasFoldRoundTrip"
PRODUCT=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
PINS={
"DuoReaderUITests/ShelfAtlasTests.swift":"39e5ac02b06f3513da448332e23dc23e0664e34834023a986efb5a3799acf6d6",
"DuoReader/ReaderScreen.swift":"da49f53e2b7853895560c5be9689604429e483f4a939a83550a28b30a8d0cd76",
"DuoReader/HingeBookWindow.swift":"8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b",
"DuoReader/ReaderLayout.swift":"bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54",
"DuoReader/StarAtlas.swift":"692f39746d0020579e37537b833c1c35ea4478bb5d2cd36cc0acb68368393d13",
"DuoReader/LibraryView.swift":"34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1",
"project.yml":"2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82",
"ci/record_shelf76.py":"ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
"ci/record_duo.py":"e5b2170bcf048caae51a89f405840357a90edc687105fa42638866af6d258cd9",
"ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
"ci/duo-transition-d09/transition_host.py":"3483da847ac4ec4febc1c82e379b1a7c954fcfa2337e760841215606878c0d30",
"ci/duo-transition-d09/decode.swift":"1be270d5f3870b7acd0d47b4bfe1bb4d76f088b451d3bfd17b3587a744d11281",
"ci/duo-files-d09/transition_validate.py":"3abf558c62328d17666d4184b8bbc0dd83ed1a23e575b8cdf47b1775daf371c2"}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,why):
    if not ok:raise RuntimeError(why)
def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args],timeout=60)
def validate(repo):
    need(repo.resolve()==repo and Path.cwd().resolve()==repo,"canonical checkout root")
    need(os.environ.get("ATLAS_FOLD_DISPOSABLE_ROOT")==str(repo),"explicit disposable checkout required")
    tmp=Path(tempfile.gettempdir()).resolve()
    need(repo.is_relative_to(tmp) and repo!=tmp,"must use temp clone")
    head=git(repo,"rev-parse","HEAD").decode().strip()
    need(head in (BASE,REQUESTED),"exact reviewed source commit required")
    need(not git(repo,"status","--porcelain"),"clean clone required")
    need(not git(repo,"diff","--name-only",FORMAL,"HEAD","--",*PRODUCT),"formal product drift")
    for p,h in PINS.items():
        x=repo/p
        need(x.is_file() and not x.is_symlink() and sha(x.read_bytes())==h,"input drift: "+p)
def prepare(repo):
    validate(repo)
    src=Path(__file__).with_name("AtlasFoldTests.swift")
    raw=src.read_bytes()
    need(sha(raw)=="fe3f05465299e4421d289c8422f0481ca7fb3648e46d4d8eb548198c7e9722a6","test source drift")
    p=repo/"DuoReaderUITests/AtlasFoldTests.swift"
    with p.open("xb") as f:f.write(raw)
    need(git(repo,"status","--porcelain").decode().strip()=="?? DuoReaderUITests/AtlasFoldTests.swift","unexpected test scope")
if __name__=="__main__":prepare(Path.cwd().resolve())
