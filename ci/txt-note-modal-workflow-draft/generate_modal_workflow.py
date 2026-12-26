#!/usr/bin/env python3
"""Dormant exact modal quote regression, one fresh workflow; stdout only."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
ANCHOR="b916a3df2ef8dd9cc5231d14361d39e1402ffa2d"
BASE="ci/txt-passage-root-workflow-draft/generate_root_workflow.py"
BASE_SHA="921d330b624377aeedff79f2dfbaa98d174d69c057d9d3e278a5756dece5e4b0"
WORKFLOW=".github/workflows/duo-txt-note-modal-d09.yml"
MESSAGE="Verify real TXT literal source and annotation modal quote [duo-txt-note-modal]"
ARTIFACT="d09-txt-note-modal-${{ github.run_id }}"
EXPERIMENT="txt-passage-modal-quote-v1"
POST="79b1ae16e72ecf6cdfcb6a997477831e301a544c3917e8b31d4556d19ee9a12a"
CASE="DuoReaderUITests/FilesRootTests/testExportPickSearchAndRead"
EXTRA={
 "ci/txt-note-modal-draft/README.md":"2ef6b6d4b0627f85fccddfd1f1b8ea285883d57ed12a1ea6fb01ee650bf22f55",
 "ci/txt-note-modal-draft/modal_note.py":"5b6da9a6637f50ca9c4073c155b0934a8dc9bf298bd56de677b5580e8d9ac360",
 "ci/txt-note-modal-draft/modal_quote.swift.txt":"90bb8b3a8256e2e9b5dbda4c4da8eee44a867e1df53c525766890e48e1969eeb",
 "ci/txt-note-modal-draft/run_modal.sh":"2aac364b8b827983038fc4baed4a35ac29b57f7a6dfeb9a5e66cb2bdc0a969ff",
 "ci/txt-note-modal-draft/test_modal_note.py":"a50e3d40569686b3a436b747d56a50a03bb576b4f171ce5549b45990fbe11ac5",
 BASE:BASE_SHA,
}
TREES={"ci/txt-note-modal-draft":"040000 tree 8255b645d0f2832b32b2febcde0f4f04fd5d4896",
       "ci/txt-passage-root-workflow-draft":"040000 tree 12d4835448f4c50cf42a8cf857b4535af985498d"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):return sp.check_output(["git","-C",str(repo),*args],timeout=90)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def replace(t,old,new):
    need(t.count(old)==1,"reviewed generator anchor drift: "+old[:80])
    return t.replace(old,new,1)
def root_generator(repo):
    raw=git(repo,"show",ANCHOR+":"+BASE)
    need(digest(raw)==BASE_SHA,"base readiness workflow generator drift")
    module=types.ModuleType("pinned_root_generator")
    exec(compile(raw,BASE,"exec"),module.__dict__)
    module.ANCHOR=ANCHOR;module.WORKFLOW=WORKFLOW;module.MESSAGE=MESSAGE;module.ARTIFACT=ARTIFACT
    module.EXTRA=dict(module.EXTRA,**EXTRA)
    module.EXTRA_TREES=dict(module.EXTRA_TREES,**TREES)
    # Keep all original actual root/source/revision/ledger/run/commit checks,
    # require both new actual modal events via modal.validate, and bind the
    # new experiment/test alongside underlying reviewed root test identity.
    bind=module.FINAL_BIND
    bind=replace(bind,'import root_ready as r','import root_ready as r\nsys.path.insert(0,"ci/txt-note-modal-draft")\nimport modal_note as modal')
    bind=replace(bind,'r.validate()','modal.need(modal.EXPERIMENT=="'+EXPERIMENT+'" and modal.POST=="'+POST+'","wrong modal experiment")\nmodal.validate()')
    bind=replace(bind,'x.startswith("TXT_PASSAGE_RECEIPT_BINDING ")','x.startswith(("TXT_PASSAGE_RECEIPT_BINDING ","TXT_NOTE_MODAL_RECEIPT_BINDING "))')
    bind=replace(bind,'print("TXT_PASSAGE_RECEIPT_BINDING",','print("TXT_NOTE_MODAL_RECEIPT_BINDING",')
    bind=replace(bind,'experiment=r.EXPERIMENT','experiment=modal.EXPERIMENT,readiness_experiment=r.EXPERIMENT')
    bind=replace(bind,'test=r.GENERATED_SHA','test=modal.POST,readiness_test=r.GENERATED_SHA')
    module.FINAL_BIND=bind
    return module
def render(repo,parent):
    root=root_generator(repo)
    # Base validation covers exact direct latest ancestor, formal source,
    # all old reviewed source + new fixed SHA/tree inputs and one new path.
    t=root.render(repo,parent)
    t=replace(t,"name: D09 real TXT literal source note with semantic Files readiness on iPhone 17","name: D09 real TXT source note modal quote on iPhone 17")
    t=replace(t,"          printf 'TXT_PASSAGE_ROOT_REGRESSIONS OK\\n' >&3",
        "          test -z \"$(find ci/txt-note-modal-draft -type l -print)\"\n"
        "          python3 -I -B -m unittest discover -s ci/txt-note-modal-draft -q 3>&-\n"
        "          printf 'TXT_NOTE_MODAL_REGRESSIONS OK\\n' >&3")
    t=replace(t,"python3 -I -B ci/txt-passage-root-draft/root_ready.py prepare 3>&-","python3 -I -B ci/txt-note-modal-draft/modal_note.py prepare 3>&-")
    old='test "$(shasum -a 256 DuoReaderUITests/FilesRootTests.swift | cut -d\' \' -f1)" = '+root.GENERATED_SHA
    t=replace(t,old,old.replace(root.GENERATED_SHA,POST))
    t=replace(t,"bash ci/txt-passage-root-draft/run_root.sh --combined-hevc","bash ci/txt-note-modal-draft/run_modal.sh --combined-hevc")
    t=replace(t,"phase=TXT_PASSAGE_RECEIPT_BINDING","phase=TXT_NOTE_MODAL_RECEIPT_BINDING")
    t=replace(t,"printf 'TXT_PASSAGE_RECEIPT_BINDING %s\\n'","printf 'TXT_NOTE_MODAL_RECEIPT_BINDING %s\\n'")
    need(t.count("ci/d09_original_gate.py --case")==1 and t.count("actions/upload-artifact@")==1 and "duo-d09-root-273" in t and "workflow_dispatch" not in t and "secrets." not in t and "host-help" not in t,"modal workflow invariant")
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
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print("TXT_NOTE_MODAL_WORKFLOW_SCOPE_ONLY_OK")
    else:sys.stdout.write(render(a.repo,a.parent))
if __name__=="__main__":main()
