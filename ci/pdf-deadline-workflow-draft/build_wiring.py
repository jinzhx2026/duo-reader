"""Dormant exact-parent one-time cooperative PDF 180m activation generator."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import re
import subprocess as sp
import tempfile

OLD=".github/workflows/duo-pdf-dual-picker-preflight-d09.yml"
NEW=".github/workflows/duo-pdf-dual-deadline-d09.yml"
OLD_SHA="79385299467a7a20b28152cdbcda6eb56cb2e0ba8260f0041d70ec20fab49625"
OLD_ACT="d328cbbf0609bb197a8c92fd629878eb5fb45a71"
OLD_PARENT="0e7eabab3594c940b6a3b70c203a592e26141d5c"
OLD_MESSAGE="Verify real dual PDF semantic picker with passive AX and precompiled HEVC [duo-pdf-dual-picker-preflight]"
MESSAGE="Verify actual dual PDF semantic picker and AX with cooperative 180m deadline [duo-pdf-dual-deadline]"
COMBINED="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
PRODUCT="1cede001a6f0767e31b81f4980e47b206ff31c60"
FIRST_AX="e36aff9ecc2e570d6f7c19b0a8983f203d75b7f3"
FRESH_AX="945cface301e9b914cdb97b4046dcb2f81cebf3d"
PICKER="c8a76b1707ebcdedc4a5dbaa999b3d463a9b4d9b"
HELPER="8f97d54111419ef23c477d5cca0df7535744b1f0"
ADMISSION="d2d884ae2f3203da4db857370e66c98f84efbfdf"
COORDINATOR="421f73f63f5ad531c511569b5dc46d522f74d2c5"
CANDIDATE="8f75df7147c8ec7e56fbadef172ecd4bc11dda9b"
CANDIDATE_TREE="857e3d923cc3a87776a5a7d7f1601688f0d107c5"
BASELINES=(COMBINED,PRODUCT,FIRST_AX,FRESH_AX,PICKER,OLD_ACT,HELPER,ADMISSION,COORDINATOR,CANDIDATE)
PRODUCT_PATHS=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
SUPPORT=("ci/d09","ci/pdf-d09","ci/pdf-dual-d09","ci/epub-d09","ci/epub-return-controls",
         "ci/format-candidates","ci/pdf-sdk273","ci/start-ab","ci/pdf-dual-picker-draft",
         "ci/cancel-decoder-preflight-draft","ci/share-persistence-draft/save_root.swift.txt")
OUTER="ci/pdf-deadline-outer-draft"
COORD="ci/pdf-deadline-coordinator-draft"
ADMIT="ci/pdf-deadline-admission-draft"
DEADLINE="ci/native-deadline-draft"
TREES={ADMIT:"f75d9bd91c72c1c0546d72c50a9b6708099cea52",
       COORD:"5e9df4ea7b1eb5020d07256772de69932e85f92a",
       OUTER:"52d5c0736ddbe4259a2831912b485dfc6854b48b",
       DEADLINE:"9ab078393ccb95951316447aa5a6a8b1124689c7"}
ADDED={
    ADMIT+"/README.md":"241e5fd72f3b9ece95d82a4982820831c48b62691a91c50951c4416ce642b157",
    ADMIT+"/admission.py":"e74b09d05775681fbcb75972dd82d9a8101209d309312a16ae522c77213e8484",
    ADMIT+"/test_admission.py":"fc465f8c6e0bf37ca8632621a4849d9c1b0f8f4255661711a6627d9ad673f5d7",
    COORD+"/README.md":"4df7e7ce4d2c9f9b9cef8a1011a944311d00503a4f8c8c357b25bb19906ae66a",
    COORD+"/coordinator.py":"006c04077894846ea35bc58e329740a0bb1775859f00cff9a860411d78104ffe",
    COORD+"/evidence.py":"f5267ec49ceb8cd002f986abc640fd2122e3540e3333dc5e92c164bd1b0d5b75",
    COORD+"/stage.py":"42775abd34b4b356cb3e8e84dae3fe3a41855274692f687718377974e21d4f77",
    COORD+"/test_coordinator.py":"28fa3b63782d1b3d36493955699f2703f1f93b74cb69fee6d4c426651765310a",
    COORD+"/workflow_contract.py":"15d27cf8e38f34310b64b4eed0cadce3c40d8ccabaedb1a7d01ff81cbdd52325",
    OUTER+"/README.md":"22803b4abc6d3fab7f8112f66c3243bcf5b72605ad318b86da6b89975ff2ca94",
    OUTER+"/outer.py":"680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca",
    OUTER+"/test_late_outer_independent.py":"1882904cc2db58d3f0d4aafbc474977f8f1cf13eea1b09efb2d8169989f62043",
    OUTER+"/test_outer.py":"0b6180f092873f26a724b238a891af57780f3cae5ded2b64f6ac041def243d30",
    OUTER+"/workflow_contract.py":"3494d51c667e8f9a98406cdf210fdac0d0b785bb03d9e0033ad55a2ef564ba33",
    DEADLINE+"/README.md":"a2fcbce133f8906646688e129a881a9ef642e1e220d799c416d5e25c585bb94e",
    DEADLINE+"/deadline.py":"128fb86e7a97e3914ec18216e8f2fc1f0ce0055f698126275387e4db1f830939",
    DEADLINE+"/test_deadline.py":"483bfdbef420ff9907cc8f4758af7ad51c732d3310fd65554eca6493eb264323",
    OLD:OLD_SHA,
}
ARTIFACT="d09-pdf-dual-deadline-${{ github.run_id }}"

def git(*args):return sp.check_output(["git",*args])
def sha(raw):return hashlib.sha256(raw).hexdigest()
def exactly(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError("reviewed source/activation anchor drift: "+repr(a[:90]))
    return s.replace(a,b)
def tree(ref,path):return git("rev-parse",ref+":"+path).decode().strip()
def regular(ref,path):
    lines=git("ls-tree",ref,"--",path).decode().splitlines()
    if len(lines)!=1 or not re.fullmatch(r"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path),lines[0]):
        raise RuntimeError("not regular exact input: "+path)
    return git("show",ref+":"+path)
def ancestry(parent):
    if git("rev-parse","--is-shallow-repository").strip()!=b"false":raise RuntimeError("full graph required")
    values={}
    for ref in BASELINES:
        git("cat-file","-e",ref+"^{commit}")
        git("merge-base","--is-ancestor",ref,parent)
        values[ref]=int(git("rev-list","--count",ref+".."+parent))
    return values
def choose_depth(values):
    if set(values)!=set(BASELINES) or any(type(n) is not int or n<0 for n in values.values()):raise RuntimeError("invalid ancestor distances")
    for n in (128,256):
        if max(values.values())+2<=n:return n
    raise RuntimeError("bounded history capacity exceeded")
def pins(wf):
    match=re.search(r"(?m)^          cat > ../inputs <<'END'\n(.*?)^          END$",wf,re.S|re.M)
    if not match:raise RuntimeError("missing historical ledger")
    out={}
    for line in match.group(1).splitlines():
        m=re.fullmatch(r"          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)",line)
        if not m or m[2] in out:raise RuntimeError("malformed input ledger")
        out[m[2]]=m[1]
    return out

def body_transform(parent,raw):
    # Load the committed contracts, not mutable working tree. No other
    # source copied to the disposable transform directory.
    with tempfile.TemporaryDirectory(prefix="pdf-outer-contract-") as name:
        root=Path(name)
        for path in (OUTER+"/workflow_contract.py",COORD+"/workflow_contract.py"):
            dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True)
            source=regular(parent,path)
            if sha(source)!=ADDED[path]:raise RuntimeError("contract drift")
            dest.write_bytes(source)
        spec=importlib.util.spec_from_file_location("pinned_outer_contract",root/(OUTER+"/workflow_contract.py"))
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        return mod.transform(root,raw,ADDED[OUTER+"/outer.py"]).decode()

# YAML-using source-only tests run locally in test_wiring.py. Pretoolchain
# on Mac uses the exact remaining stdlib test suites; actual age smoke
# runs after the historical pinned age archive is verified, before native.
COORD_TESTS=("test_native_success_exact_absence_and_strict_once","test_no_strict_on_failed_native_wrong_identity_or_missing_absence",
    "test_nonblocking_lock_and_stale_after_append","test_exact_runner_cleanup_first_same_waits","test_receipt_ledger_binder",
    "test_strict_completion_outside_admitted_and_active_cutoffs","test_private_log_mode_and_prospective_byte_limit",
    "test_duplicate_cleanup_result_rejected","test_duplicate_device_inventory_mapping_rejected")
OUTER_TESTS=("test_boundary_both_outcomes_and_exact_transfer","test_late_setup_cancel_and_insufficient_full_budgets",
    "test_late_or_cancelled_pipeline_not_published","test_transfer_guard_rejects_late_or_known_cancel","test_direct_child_timeout_and_failure",
    "test_boundary_and_transfer_duplicate_json_rejected","test_late_prepared_fsync_and_final_receipt_fsync_remove_cipher",
    "test_rename_crosses_deadline_removes_exact_late_object","test_guard_publication_chronology_and_post_output_guard",
    "test_known_init_cancellation_persists_no_later_seal","test_finalizer_requires_actual_success_and_completion_within_upload_end")
AGE_TESTS=("test_real_allowlist_age_pipeline_synthetic_failure_receipt","test_real_allowlist_empty_proof_does_not_fabricate_receipt")

def test_command(path,klass,names):
    return "python3 -I -B "+path+" "+" ".join(klass+"."+n for n in names)+" -v 3>&-"

def build(parent,out):
    require=lambda ok,msg: None if ok else (_ for _ in ()).throw(RuntimeError(msg))
    require(re.fullmatch(r"[a-f0-9]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent required")
    values=ancestry(parent);depth=choose_depth(values)
    require(not git("ls-tree",parent,"--",NEW),"new activation already exists")
    require(git("show","-s","--format=%T",CANDIDATE).decode().strip()==CANDIDATE_TREE,"candidate commit tree drift")
    raw=regular(parent,OLD)
    require(sha(raw)==OLD_SHA and raw==regular(OLD_ACT,OLD),"historical workflow drift")
    require(not git("diff","--name-only",PRODUCT,parent,"--",*PRODUCT_PATHS),"formal product drift")
    require(not git("diff","--name-only",OLD_ACT,parent,"--",*SUPPORT),"historical support drift")
    for p,h in TREES.items():require(tree(parent,p)==h,"reviewed support tree drift: "+p)
    old=pins(raw.decode())
    require(len(old)==80 and not set(old)&set(ADDED),"historical pin ledger drift")
    inputs=dict(old,**ADDED)
    for p,h in inputs.items():require(sha(regular(parent,p))==h,"pinned input drift: "+p)
    wf=body_transform(parent,raw)
    require(wf.count("timeout-minutes: 180")==1 and "coordinator.py run-disposable" in wf,"reviewed body drift")
    wf=exactly(wf,"name: D09 actual semantic dual PDF picker, passive AX and precompiled HEVC on iPhone 17",
             "name: D09 actual dual PDF picker/AX with cooperative 180m boundary")
    wf=exactly(wf,OLD,NEW,3)
    wf=exactly(wf,OLD_PARENT,parent,3)
    wf=exactly(wf,OLD_MESSAGE,MESSAGE)
    wf=exactly(wf,"--depth=128 ",f"--depth={depth} ")
    st=wf.index("          # BEGIN PINNED BASELINE ANCESTRY")
    en=wf.index("          # END PINNED BASELINE ANCESTRY",st)
    checks=["          # BEGIN PINNED BASELINE ANCESTRY"]
    for ref,n in values.items():checks.extend([f"          git cat-file -e {ref}^{{commit}}",
        f"          git merge-base --is-ancestor {ref} HEAD",f'          test "$(git rev-list --count {ref}..HEAD)" = "{n+1}"'])
    wf=wf[:st]+"\n".join(checks)+"\n"+wf[en:]
    added="".join(f"          {h}  {p}\n" for p,h in sorted(ADDED.items()))
    wf=exactly(wf,"          END\n          printf",added+"          END\n          printf")
    checks="".join(f'          test "$(git rev-parse HEAD:{p})" = "{h}"\n' for p,h in TREES.items())
    wf=exactly(wf,"          shasum -a 256 -c ../inputs\n",checks+"          shasum -a 256 -c ../inputs\n")
    wf=exactly(wf,"ci/share-persistence-draft/save_root.swift.txt -type l -print)",
               "ci/share-persistence-draft/save_root.swift.txt "+" ".join(TREES)+" -type l -print)")
    tests=[
        "python3 -I -B -m unittest discover -s "+DEADLINE+" -v 3>&-",
        "python3 -I -B -m unittest discover -s "+ADMIT+" -v 3>&-",
        test_command(COORD+"/test_coordinator.py","CoordinatorTests",COORD_TESTS),
        test_command(OUTER+"/test_outer.py","OuterTests",OUTER_TESTS),
        "python3 -I -B "+OUTER+"/test_late_outer_independent.py "+OUTER+" -v 3>&-",
    ]
    wf=exactly(wf,"          printf 'PDF_DUAL_PICKER_PREFLIGHT_REGRESSIONS OK\\n' >&3",
               "".join("          "+x+"\n" for x in tests)+"          printf 'PDF_DUAL_DEADLINE_REGRESSIONS OK\\n' >&3")
    # Ensure the two local-real-age tests cannot silently skip on the native
    # host: point their existing local fixture path to this exact already
    # verified Darwin binary. No additional downloads or actual proof.
    age='          test "$(../age/age --version)" = v1.3.1\n'
    wf=exactly(wf,age,age+
        "          mkdir -m 700 -p ../tools-local/age\n"
        "          cp ../age/age ../tools-local/age/age\n"
        "          test -x ../tools-local/age/age\n"
        "          "+test_command(OUTER+"/test_outer.py","OuterTests",AGE_TESTS)+"\n")
    wf=exactly(wf,"name: d09-pdf-dual-ax-${{ github.run_id }}","name: "+ARTIFACT)
    require(pins(wf)==inputs,"new pin ledger mismatch")
    require("ci/d09_original_gate.py --case" not in wf and wf.count("coordinator.py run-disposable")==1,
            "strict gate duplication or wrapper drift")
    require(wf.count("github.run_attempt == '1'")==1 and f"paths: [{NEW}]" in wf,"activation fence drift")
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    require(out!=repo and repo not in out.parents,"output must be outside checkout")
    target=out/NEW
    for d in (out/".github",out/".github/workflows"):require(not d.is_symlink(),"unsafe output path")
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(wf)
    print("parent",parent,"depth",depth,"ancestor distances",values,"pins",len(inputs),"workflow",sha(wf.encode()),"message",MESSAGE)
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--parent",required=True);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();build(a.parent,a.out)
