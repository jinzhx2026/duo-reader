"""Reuse pinned old generator for a distinct fresh followup; no activation."""
import argparse,hashlib,os,re,subprocess as sp,sys,tempfile
from pathlib import Path
DIR="ci/modular-compile-followup-draft"
OLD="ci/modular-compile-gate-draft"
NEW=".github/workflows/duo-six-module-compile-followup.yml"
OLD_NEW=".github/workflows/duo-six-module-compile-only.yml"
MESSAGE="Compile corrected collection harness and six frozen modules [duo-six-module-compile-followup]"
PRIOR="244b796d218f965a1006b7470a8eec6304db34c7"
PINS={
OLD+"/build_wiring.py":"afdd727f4b24d544c7c36650a0acbcdb75e109b1a3fe78270437e9c5b7aeae62",
DIR+"/compile.py":"e18fdf0e790637d1a045bf7bd64cfaf7b38f7b83fd40db8b49cb39200d849e53",
"DuoReader/PersonalShelf.swift":"baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89",
"DuoReader/DuoReaderApp.swift":"d3dfaba6264999198f5367e4c1536715ee3d5ce73e8dae2d9a47db9fbd9b06f9",
"DuoReader/LibraryTexts.swift":"051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8",
"DuoReader/LibraryCatalog.swift":"1dec9eb355a2adca7c7d89db3f6f36720c55a3d5f0b7e410eaac757ce513dec9",
OLD_NEW:"cffb2b8be0b5c1cf08b8279f5fc96949a5331aa4ea8efdfb5b8d2273ec79ae35",
}
ROOT=Path.cwd()
def replace(text,old,new):
    if text.count(old)!=1:raise RuntimeError("exact workflow template drift "+old)
    return text.replace(old,new)
def build(parent,out):
    path=ROOT/(OLD+"/build_wiring.py")
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PINS[OLD+"/build_wiring.py"]:raise RuntimeError("old generator drift")
    sys.path.insert(0,str(path.parent))
    import importlib.util
    spec=importlib.util.spec_from_file_location("old_gate_builder",path)
    b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
    b.git("merge-base","--is-ancestor",PRIOR,parent)
    for p,h in PINS.items():
        if b.sha(b.blob(parent,p))!=h:raise RuntimeError("followup input changed "+p)
        if not p.startswith(DIR+"/") and b.sha(b.blob(PRIOR,p))!=h:raise RuntimeError("prior input changed "+p)
    b.NEW=NEW;b.MESSAGE=MESSAGE;b.PINS.update(PINS);b.BASELINES+= (PRIOR,)
    with tempfile.TemporaryDirectory(prefix="compile-followup-template-") as t:
        b.build(parent,Path(t));text=(Path(t)/NEW).read_text()
    text=replace(text,"name: Six independent modules compile only","name: Six independent modules compile followup only")
    text=replace(text,"- name: Source fixtures and one compile only","- name: Corrected collection fixture and one compile only")
    text=replace(text,OLD+"/compile.py --ref",DIR+"/compile.py --ref")
    text=replace(text,"grep -qx 'SIX MODULES FIXTURES AND COMPILE ONLY OK'","grep -qx 'FOLLOWUP_COLLECTION_AND_APP_COMPILE_ONLY OK'")
    text=replace(text,"SIX_MODULE_FIXTURES_AND_COMPILE_ONLY OK","FOLLOWUP_COLLECTION_AND_APP_COMPILE_ONLY OK")
    text=replace(text,"name: six-module-compile-diagnostics-","name: six-module-compile-followup-diagnostics-")
    text=replace(text,"grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$'","grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FROZEN_FIXTURES_RUN 51965052189 E06 D05 D06 B08 C-audio D10-helper D10-plan shared-reader$'")
    # The only prior workflow path mention is its hash pin; trigger exclusively new.
    out=out.resolve();repo=ROOT.resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(text)
    print("FOLLOWUP",parent,b.sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",required=True,type=Path);a=p.parse_args();build(a.parent,a.out)
