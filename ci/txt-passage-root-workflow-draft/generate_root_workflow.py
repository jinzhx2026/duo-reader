#!/usr/bin/env python3
"""Dormant, exact one-time TXT passage readiness activation; stdout only."""
import argparse,contextlib,hashlib,io,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
ANCHOR="7b987458830cab226d9e69af5c2477dd8e175288"
BASE_GENERATOR="ci/txt-passage-workflow-draft/build_wiring.py"
BASE_SHA="1073a9d6a00a495c4954097146cb0506f5c367defe3b3cd2604cc0074ae3d386"
WORKFLOW=".github/workflows/duo-txt-passage-root-d09.yml"
MESSAGE="Verify real TXT literal source and annotation with semantic Files readiness [duo-txt-passage-root]"
ARTIFACT="d09-txt-passage-root-${{ github.run_id }}"
CASE="DuoReaderUITests/FilesRootTests/testExportPickSearchAndRead"
EXPERIMENT="txt-passage-semantic-root-v1"
GENERATED_SHA="f031e402c6e404ec8f9aa8f7b46d3e7c589853d51950c7a6ff05afa086c5a48e"
ROOT_DIR="ci/txt-passage-root-draft"
EXTRA={
 ROOT_DIR+"/README.md":"efe98bc37c5be4ddee77aea29082a87ef7e0579c0cddb426ed9a6f3e71ec18fe",
 ROOT_DIR+"/root_ready.py":"caa804e501ce975295b310ba222dd6cd87d0d7602e519d52fee6c74addf2a038",
 ROOT_DIR+"/run_root.sh":"d7226c62bcc0ad2292773fd13a1902332f9d6c423f3b4152b235c53209a0e95e",
 ROOT_DIR+"/test_root_ready.py":"4790d59e7e72f1b0c29b2fa1519acd25155cb03a105b81f81d98dac391d877bf",
 "ci/duo-files-picker-draft/picker_prepare.py":"05e46975542b09d95505939fd88239ca1673d0bae415344f173a39bd461df7ec",
 "ci/share-persistence-draft/save_root.swift.txt":"02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0",
 BASE_GENERATOR:BASE_SHA,
}
EXTRA_TREES={
 ROOT_DIR:"040000 tree 268dca53832a16e4980a1275df15d31282b9d0ae",
 "ci/txt-passage-workflow-draft":"040000 tree 7c4280dfce085b7d491d70d28afc4590294b8be6",
 "ci/duo-files-picker-draft/picker_prepare.py":"100644 blob f2259e1cc2c1d5528fc74f7588355623432d6246",
 "ci/share-persistence-draft/save_root.swift.txt":"100644 blob c43cbd06359ddae2b639c504df8acf1de3daf379",
}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):return sp.check_output(["git","-C",str(repo),*args],timeout=90)
def digest(data):return hashlib.sha256(data).hexdigest()
def base_generator(repo,parent):
    raw=git(repo,"show",ANCHOR+":"+BASE_GENERATOR)
    need(digest(raw)==BASE_SHA,"reviewed original TXT passage generator byte drift")
    module=types.ModuleType("pinned_txt_passage_generator")
    exec(compile(raw,BASE_GENERATOR,"exec"),module.__dict__)
    module.git=lambda *args:git(repo,*args)
    # Preserve original reviewed source, native case, donor, product/gate
    # requirements. Extend actual pinned supports and one distinct trigger.
    module.WORKFLOW=WORKFLOW;module.MESSAGE=MESSAGE;module.ARTIFACT=ARTIFACT
    module.REVIEWED=dict(module.REVIEWED,**EXTRA)
    module.DIRS=module.DIRS+(ROOT_DIR,)
    module.EXTRA=module.EXTRA+tuple(EXTRA)
    module.BASELINES=module.BASELINES+(ANCHOR,)
    return module
def validate_parent(repo,parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) is not None,"full exact parent SHA required")
    need(git(repo,"rev-parse","--is-shallow-repository").decode().strip()=="false","complete local ancestry required")
    need(git(repo,"rev-parse","--verify",parent+"^{commit}").decode().strip()==parent,"not exact parent")
    try:git(repo,"merge-base","--is-ancestor",ANCHOR,parent)
    except sp.CalledProcessError:raise ValueError("reviewed readiness ancestor absent") from None
    need(not git(repo,"ls-tree",parent,"--",WORKFLOW),"one-time readiness workflow already exists")
    base=base_generator(repo,parent)
    for path,meta in EXTRA_TREES.items():
        row=meta+"\t"+path
        for ref in (ANCHOR,parent):
            need(git(repo,"ls-tree",ref,"--",path).decode().strip()==row,"readiness support tree drift: "+path)
    for path,sha in base.REVIEWED.items():
        need(digest(git(repo,"show",parent+":"+path))==sha,"reviewed semantic source drift: "+path)
    # Freeze relevant reviewed dependency bytes against the exact anchor,
    # including original donor, pass/record/seal and source/gate tools.
    support=tuple(base.DIRS)+tuple(base.EXTRA)
    old=git(repo,"ls-tree","-r",ANCHOR,"--",*support)
    current=git(repo,"ls-tree","-r",parent,"--",*support)
    need(old==current,"reviewed passage support path/mode/blob drift")
    return base
# Executes only after unmodified native runner and existing original sample
# gate actually succeed. All identity facts remain in private run.log.
FINAL_BIND=r'''import hashlib, json, os, re, subprocess, sys
from pathlib import Path
sys.path.insert(0,"ci/txt-passage-root-draft")
import root_ready as r
r.need(r.EXPERIMENT=="txt-passage-semantic-root-v1" and r.GENERATED_SHA=="f031e402c6e404ec8f9aa8f7b46d3e7c589853d51950c7a6ff05afa086c5a48e","wrong readiness experiment")
r.need(r.passage.CASE=="DuoReaderUITests/FilesRootTests/testExportPickSearchAndRead","wrong literal/source case")
r.validate()
proof=Path("citation-proof")
r.need(r.d09.absent(proof/"manifest.json"),"presealing manifest already present")
checks=r.d09.read_json(proof/"checks.json")
r.passage.successful_checks(checks)
r.need(all(checks[k] is True for k in ("fresh_catalog","source_position","persisted_annotation")),"actual same-source annotation storage did not pass")
logs=r.d09.evidence_file(proof/"run.log",8<<20).decode(errors="replace")
prefix="D09 ORIGINAL SAMPLE GATE OK "
rows=[line[len(prefix):] for line in logs.splitlines() if line.startswith(prefix)]
r.need(len(rows)==1 and "D09 ORIGINAL SAMPLE GATE REJECTED" not in logs,"missing unique complete original sample gate")
gate=json.loads(rows[0],object_pairs_hook=r.d09.unique_pairs)
r.need(set(gate)=={"mode","originals"} and gate["mode"]=="pre-seal" and set(gate["originals"])=={"01-export","02-import"},"wrong original gate identity")
for ledger in gate["originals"].values():
    r.need(set(ledger)=={"count","timescale","codec"} and type(ledger["count"]) is int and ledger["count"]>1 and type(ledger["timescale"]) is int and ledger["timescale"]>0 and ledger["codec"] in ("hvc1","hev1"),"bad original encoded ledger")
r.need(not any(x.startswith("TXT_PASSAGE_RECEIPT_BINDING ") for x in logs.splitlines()),"duplicate receipt binding")
run=os.environ["GITHUB_RUN_ID"];commit=os.environ["GITHUB_SHA"]
r.need(re.fullmatch(r"[0-9]{1,20}",run) is not None and re.fullmatch(r"[0-9a-f]{40}",commit) is not None,"invalid run/commit identity")
r.need(subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==commit,"receipt commit not checkout")
fixture=r.d09.DIGEST
r.need(hashlib.sha256(r.d09.EXPECTED).hexdigest()==fixture and r.passage.REVISION=="import-1:"+fixture,"wrong verified source revision")
print("TXT_PASSAGE_RECEIPT_BINDING",json.dumps(dict(version="D09-1",experiment=r.EXPERIMENT,case=r.passage.CASE,run=run,commit=commit,test=r.GENERATED_SHA,archive_sha256=fixture,source_paragraph=1,source_revision=r.passage.REVISION,quote_sha256=hashlib.sha256(r.passage.QUOTE.encode()).hexdigest(),note_sha256=hashlib.sha256(r.passage.NOTE.encode()).hexdigest(),originals=gate["originals"]),sort_keys=True),flush=True)
'''
def render(repo,parent):
    base=validate_parent(repo,parent)
    with tempfile.TemporaryDirectory() as folder:
        with contextlib.redirect_stdout(io.StringIO()):
            target=base.build(parent,Path(folder))
        t=target.read_text()
    replace=base.replace
    t=replace(t,"name: D09 real imported TXT literal search and source note on iPhone 17","name: D09 real TXT literal source note with semantic Files readiness on iPhone 17")
    # Strengthen the base generator's one-new-workflow scope with exact mode.
    check='          test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "'+WORKFLOW+'"'
    t=replace(t,check,check+'\n          test "$(git ls-tree HEAD -- '+WORKFLOW+' | cut -d\' \' -f1)" = 100644')
    t=replace(t,"          printf 'TXT_PASSAGE_REGRESSIONS OK\\n' >&3",(
        "          test -z \"$(find ci/txt-passage-root-draft ci/duo-files-picker-draft/picker_prepare.py ci/share-persistence-draft/save_root.swift.txt -type l -print)\"\n"
        "          python3 -I -B -m unittest discover -s ci/txt-passage-root-draft -q 3>&-\n"
        "          printf 'TXT_PASSAGE_ROOT_REGRESSIONS OK\\n' >&3"))
    # Actual generated source mutation in isolated archive before toolchain.
    clean='          test -z "$(git status --short --untracked-files=all)"'
    prep=[
        '          prep=$(mktemp -d "$temp/txt-passage-root-prep.XXXXXXXX")',
        '          git archive HEAD | tar -x -C "$prep"',
        '          (cd "$prep"',
        '            python3 -I -B ci/txt-passage-root-draft/root_ready.py prepare 3>&-',
        '            test "$(shasum -a 256 DuoReaderUITests/FilesRootTests.swift | cut -d\' \' -f1)" = '+GENERATED_SHA,
        '          )',
        '          rm -rf -- "$prep"',clean,
    ]
    t=replace(t,clean,"\n".join(prep))
    t=replace(t,"bash ci/txt-passage-d09/run.sh --combined-hevc","bash ci/txt-passage-root-draft/run_root.sh --combined-hevc")
    # Existing original gate called exactly once, with extra regular private
    # log precondition; never substitute our pre-seal identity check for it.
    original=f"            python3 -I -B ci/d09_original_gate.py --case {CASE} >>citation-proof/run.log 2>&1 3>&- || result=fail"
    t=replace(t,original,(
        "            if [[ -f citation-proof/run.log && ! -L citation-proof/run.log && -s citation-proof/run.log ]]; then\n"
        +original+"\n            else result=fail; fi"))
    bind=[
        "          phase=TXT_PASSAGE_RECEIPT_BINDING",
        '          if [[ "$result" == pass ]]; then',
        "            python3 -I -B - >> citation-proof/run.log 2>&1 3>&- <<'TXT_BIND' || result=fail",
        *["          "+line for line in FINAL_BIND.rstrip("\n").splitlines()],
        "          TXT_BIND",
        "            printf 'TXT_PASSAGE_RECEIPT_BINDING %s\\n' \"$result\" >&3",
        "          fi",
        "          phase=SEAL",
    ]
    t=replace(t,"          phase=SEAL","\n".join(bind))
    need(t.count("ci/d09_original_gate.py --case")==1 and t.count("actions/upload-artifact@")==1 and "duo-d09-root-273" in t and "workflow_dispatch" not in t and "secrets." not in t and "bash ci/txt-passage-root-draft/run_root.sh --combined-hevc" in t,"workflow invariant")
    return t
def verify_activation(repo,parent,head):
    expected=render(repo,parent).encode()
    need(re.fullmatch(r"[0-9a-f]{40}",head) is not None,"exact child SHA required")
    need(git(repo,"show","-s","--format=%P",head).decode().strip()==parent,"wrong direct parent")
    need(git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"wrong trigger message")
    need(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+WORKFLOW,"unexpected activation paths")
    need(git(repo,"ls-tree",head,"--",WORKFLOW).startswith(b"100644 blob "),"wrong workflow mode")
    need(git(repo,"show",head+":"+WORKFLOW)==expected,"workflow/experiment bytes drift")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True);p.add_argument("--parent",required=True);p.add_argument("--verify-head")
    a=p.parse_args()
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print("TXT_PASSAGE_ROOT_SCOPE_ONLY_OK")
    else:sys.stdout.write(render(a.repo,a.parent))
if __name__=="__main__":main()
