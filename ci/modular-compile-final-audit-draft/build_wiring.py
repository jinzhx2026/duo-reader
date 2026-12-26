"""Generate one fresh compile-only workflow from the exact old private-log template."""
import argparse, hashlib, importlib.util, tempfile
from pathlib import Path
DIR="ci/modular-compile-final-audit-draft"
OLD="ci/modular-compile-gate-draft"
NEW=".github/workflows/duo-six-module-final-audit.yml"
MESSAGE="Compile six frozen modules with strict generated plist audit [duo-six-module-final-audit]"
PRIOR="f4d09dc80650bc0549a7e64321faf158d6f7149f"
PRIOR_COLLECTION="76b048ba743333c0a6e99ae79ccc4effe5cd3db6"
PRIOR_FIRST="244b796d218f965a1006b7470a8eec6304db34c7"
PINS={
"project.yml":"2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82",
"ci/modular-compile-account-followup-draft/compile.py":"82ea43fd701e20f3b365f25ca8679165dbb2a8e16514ab1cec93977312cabcdf",
".github/workflows/duo-six-module-compile-account-followup.yml":"c4270c89f1812bb4bb94dd4f5682905844937c4a28f6dac6cdb92779ed63ff97",
DIR+"/audit.py":"17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927",
".github/workflows/duo-inner-compile-recovery.yml":"40bf78aa8ce9b031dc3956d8bb2f0680dce9ebade975925b7ba962864a668e52",
OLD+"/build_wiring.py":"afdd727f4b24d544c7c36650a0acbcdb75e109b1a3fe78270437e9c5b7aeae62",
"ci/modular-compile-followup-draft/compile.py":"e18fdf0e790637d1a045bf7bd64cfaf7b38f7b83fd40db8b49cb39200d849e53",
DIR+"/compile.py":"0ca5962c08a5179b30d898399dd7e68ac59c4d9144470b3550f0cd8e373a687f",
".github/workflows/duo-six-module-compile-followup.yml":"4101529b86046a365befb79a96154f7b467478c59d9da81b78df1a7464bd1188",
".github/workflows/duo-six-module-compile-only.yml":"cffb2b8be0b5c1cf08b8279f5fc96949a5331aa4ea8efdfb5b8d2273ec79ae35",
}
def replace(text,old,new):
    if text.count(old)!=1:raise RuntimeError("exact template drift "+old)
    return text.replace(old,new)
def build(parent,out):
    path=Path(OLD+"/build_wiring.py")
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PINS[OLD+"/build_wiring.py"]:raise RuntimeError("old generator drift")
    spec=importlib.util.spec_from_file_location("old_gate_builder",path)
    b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
    for prior in (PRIOR_FIRST,PRIOR_COLLECTION,PRIOR):b.git("merge-base","--is-ancestor",prior,parent)
    for p,h in PINS.items():
        if b.sha(b.blob(parent,p))!=h:raise RuntimeError("followup input drift "+p)
        if not p.startswith(DIR+"/") and b.sha(b.blob(PRIOR,p))!=h:raise RuntimeError("prior input drift "+p)
    b.NEW=NEW;b.MESSAGE=MESSAGE;b.PINS.update(PINS);b.BASELINES+=(PRIOR_FIRST,PRIOR_COLLECTION,PRIOR)
    with tempfile.TemporaryDirectory(prefix="account-compile-template-") as t:
        b.build(parent,Path(t));text=(Path(t)/NEW).read_text()
    text=replace(text,"name: Six independent modules compile only","name: Six independent modules final generated scope audit")
    text=replace(text,"- name: Source fixtures and one compile only","- name: Verified account, one compile, exact generated scope")
    text=replace(text,OLD+"/compile.py --ref",DIR+"/compile.py --ref")
    text=replace(text,"          result=pass\n","          result=pass\n          runner_account=$(/usr/bin/id -un)\n          [[ \"$runner_account\" =~ ^[A-Za-z_][A-Za-z0-9_.-]{0,63}$ ]]\n")
    text=replace(text,'env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8','env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account"')
    text=replace(text,"grep -qx 'SIX MODULES FIXTURES AND COMPILE ONLY OK'","grep -qx 'FOLLOWUP_FINAL_SCOPE_AND_APP_COMPILE_ONLY OK'")
    text=replace(text,"SIX_MODULE_FIXTURES_AND_COMPILE_ONLY OK","FOLLOWUP_FINAL_SCOPE_AND_APP_COMPILE_ONLY OK")
    text=replace(text,"name: six-module-compile-diagnostics-","name: six-module-final-audit-diagnostics-")
    text=replace(text,"grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$'","grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FROZEN_FIXTURES_RUN 51965052189 E06 D05 D06 B08 C-audio D10-helper D10-plan shared-reader$|^PRIOR_COLLECTION_FIXTURE_RUN 51966622768 shared-collection-compile shared-collection-fixture catalog-local-url-shape$|^PRIOR_APP_COMPILE_RUN 51969047516 APP-COMPILE-OK final-source-scope-failed$'")
    out=out.resolve();repo=Path.cwd().resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(text)
    print("FINAL AUDIT",parent,b.sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",required=True,type=Path);a=p.parse_args();build(a.parent,a.out)
