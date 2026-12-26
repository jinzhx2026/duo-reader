#!/usr/bin/env python3
"""Dormant one-time real Share/Open TXT persistence workflows, stdout only."""
import argparse, hashlib, re, subprocess as sp, sys, types
from pathlib import Path

ANCHOR="11a97c0dc744f38ca840ca50adb63fb844f46524"
BASE_GENERATOR="ci/share-workflow-draft/generate_share_workflow.py"
BASE_SHA="f6f8c63588e883570d4a3ad7f140cffaa286bd4464a6c928d55d76e26da98136"
EXPERIMENT="actual-txt-share-open-cold-v1"
TEST_SHA="1e3833bea214599725c9b7d4cf40895f0bc2becd455e17f7e2c8c61d037cb583"
OBSERVERS={"share":"8328838cfad77a0fdca93b0c1192e6e6cbd6136a9e5702ba4ba7e1256a04a9ad",
           "open":"ca4891990a177c5154a8155984e91b2109d0b10fca7def0415c7d33b0ff2e98c"}
ROUTES={
"share":("D09 actual TXT Files Share and second cold persistence",".github/workflows/duo-share-txt-cold-persistence-d09.yml","Verify actual Files Share TXT and second cold persistence [duo-share-txt-cold]"),
"open":("D09 actual TXT OS Open With and second cold persistence",".github/workflows/duo-os-open-txt-cold-persistence-d09.yml","Verify actual OS Open With TXT and second cold persistence [duo-os-open-txt-cold]"),
}
EXTRA_TREES={
 "ci/share-persistence-draft":"040000 tree 213c0ffd1b854e6357bb9e16c3357ea832cd6bda",
 "ci/share-format-matrix":"040000 tree 96a22adfa05b76cb8407ad2aca7830e48a1d031b",
 BASE_GENERATOR:"100644 blob 7cf9361d14c61da2c6d2279bd9ac1ac3af8cef8f",
 "ci/duo-files-picker-draft/picker_prepare.py":"100644 blob f2259e1cc2c1d5528fc74f7588355623432d6246",
 "ci/pdf-d09/Courier.swift":"100644 blob 73b8719829106206ac5e26d466a858513d545a48",
 "ci/pdf-d09/project.yml":"100644 blob 7274db0cc0e6ccbe307e6431a654366366093970",
 "ci/pdf-d09/pdf_d09.py":"100644 blob 478cbc93e6730563c28b0a4be45959c917deb2e2",
 "ci/pdf-d09/HarborMixed.pdf":"100644 blob 3eee8538dd886164307f3116cede3f3e76db6d18",
 "ci/docx-d09/Courier.swift":"100644 blob 4356b67f5b9b4dee9750dd67d4e4bcfb2c4a2564",
 "ci/docx-d09/project.yml":"100644 blob c6e17510032b897031f7ff7aad6198efb0edb7aa",
 "ci/docx-d09/docx_d09.py":"100644 blob 588e888455b8d5ab4c8d657304e09a1cc94dedf9",
 "ci/docx-sdk273/Harbor.b64":"100644 blob 4b557d92ac51e9cbb0da77b9a5b22d72c97171e2",
}
SIX={
 "README.md":"c4e5391f02a1d0b53279bbfb12917e0f471ac7469318e6e1f30829eafd2ab5c0",
 "persistence.py":"5f184ea41e3669dee8f358e61f065d98c1f6f43b30585e9692195d6c9e333617",
 "restart.swift.txt":"ae00a79f10c0be6e51470b907d5215570c6505fd281bd866d553a5a95283e0e0",
 "run_persistence.sh":"8c402b6dff80945907210d53ea0ceef3f62f9915439cfb10015c3de3ad114832",
 "save_root.swift.txt":"02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0",
 "test_persistence.py":"dede37f098db8c58f37e10eed6d8900b3ffb347d9fa28e68320f26943c6b9632",
}
def need(ok,msg):
    if not ok: raise ValueError(msg)
def git(repo,*args):
    return sp.check_output(["git","-C",str(repo),*args],timeout=60)
def digest(data):return hashlib.sha256(data).hexdigest()
def base_generator(repo):
    data=git(repo,"show",ANCHOR+":"+BASE_GENERATOR)
    need(digest(data)==BASE_SHA,"reviewed base generator bytes changed")
    module=types.ModuleType("pinned_share_generator")
    exec(compile(data,BASE_GENERATOR,"exec"),module.__dict__)
    return module

def validate_parent(repo,parent,route):
    need(route in ROUTES,"unknown route")
    base=base_generator(repo)
    depth=base.validate_parent(repo,parent,True)
    try:
        git(repo,"cat-file","-e",ANCHOR+"^{commit}")
        git(repo,"merge-base","--is-ancestor",ANCHOR,parent)
    except sp.CalledProcessError:
        raise ValueError("required persistence anchor missing") from None
    need(int(git(repo,"rev-list","--count",ANCHOR+".."+parent))+2+base.DEPTH_RESERVE<=depth,"persistence ancestry depth")
    for path,meta in EXTRA_TREES.items():
        row=meta+"\t"+path
        need(base.entry(repo,ANCHOR,path)==row and base.entry(repo,parent,path)==row,"reviewed persistence dependency drift: "+path)
    for filename,sha in SIX.items():
        path="ci/share-persistence-draft/"+filename
        need(digest(git(repo,"show",parent+":"+path))==sha,"six-file byte drift: "+filename)
    need(not base.entry(repo,parent,ROUTES[route][1]),"one-time route workflow already exists; do not overwrite or rerun")
    return base,depth

def pins(repo,parent,support):
    result=[]
    for row in git(repo,"ls-tree","-r",parent,"--",*support).decode().splitlines():
        meta,path=row.split("\t")
        need(meta.startswith(("100644 blob ","100755 blob ")) and re.fullmatch(r"[A-Za-z0-9_./-]+",path),"unsafe input mode/path")
        result.append(digest(git(repo,"show",parent+":"+path))+"  "+path)
    return result

# Executed only in the sanitized workflow shell after the enhanced native
# wrapper (which itself performs the actual full original sample gate) passes.
# Appends neutral receipt identity inside the same private run.log; never
# substitutes an alternate success or a different route's case.
FINAL_BIND=r'''import json, os, re, subprocess, sys
from pathlib import Path
sys.path.insert(0,"ci/share-persistence-draft")
import persistence as p
route=sys.argv[1]
expected_case=sys.argv[2]
expected_observer=sys.argv[3]
p.need(p.EXPERIMENT=="actual-txt-share-open-cold-v1" and p.TEST_SHA=="1e3833bea214599725c9b7d4cf40895f0bc2becd455e17f7e2c8c61d037cb583","wrong experiment preparation")
p.need(p.m.case(route,"txt")==expected_case and p.OBSERVERS[route][1]==expected_observer,"wrong route/case observer")
p.validate(route)
proof=Path("citation-proof")
p.need(p.d09.absent(proof/"manifest.json"),"pre-seal manifest must not exist")
logs=p.d09.evidence_file(proof/"run.log",8<<20).decode(errors="replace")
prefix="D09 ORIGINAL SAMPLE GATE OK "
rows=[x[len(prefix):] for x in logs.splitlines() if x.startswith(prefix)]
p.need(len(rows)==1 and "D09 ORIGINAL SAMPLE GATE REJECTED" not in logs,"missing unique actual native original sample gate")
gate=json.loads(rows[0],object_pairs_hook=p.d09.unique_pairs)
p.need(set(gate)=={"mode","originals"} and gate["mode"]=="pre-seal" and set(gate["originals"])=={"01-export","02-import"},"wrong original gate identity")
for evidence in gate["originals"].values():
    p.need(set(evidence)=={"count","timescale","codec"} and type(evidence["count"]) is int and evidence["count"]>1 and type(evidence["timescale"]) is int and evidence["timescale"]>0 and evidence["codec"] in ("hvc1","hev1"),"bad exact encoded ledger")
p.need(not any(x.startswith("PERSIST_RECEIPT_BINDING ") for x in logs.splitlines()),"repeated receipt binding")
run=os.environ["GITHUB_RUN_ID"]
commit=os.environ["GITHUB_SHA"]
p.need(re.fullmatch(r"[0-9]{1,20}",run) is not None and re.fullmatch(r"[0-9a-f]{40}",commit) is not None,"invalid receipt run/commit")
p.need(subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==commit,"receipt commit not checkout")
print("PERSIST_RECEIPT_BINDING",json.dumps(dict(version="D09-1",experiment=p.EXPERIMENT,route=route,case=expected_case,run=run,commit=commit,test=p.TEST_SHA,observer=expected_observer,originals=gate["originals"]),sort_keys=True),flush=True)
'''
def render(repo,parent,route):
    base,depth=validate_parent(repo,parent,route)
    title,path,message=ROUTES[route]
    old_title,old_path,old_message=base.ROUTES[route]
    t=base.render(repo,parent,route,True)
    replace=base.replace_once
    # Render a one-time *different* workflow: never reactivate previous smoke.
    t=replace(t,"name: "+old_title,"name: "+title)
    old_status=base.status(repo,parent,old_path)
    if old_status!="A":
        t=replace(t,"$(printf '%s\\t%s' "+old_status+" "+old_path+")","$(printf '%s\\t%s' A "+old_path+")")
    t=t.replace(old_path,path)
    t=replace(t,old_message,message)
    t=replace(t,"name: d09-"+route+"-","name: d09-"+route+"-txt-cold-")
    t=replace(t,"for ancestor in "+" ".join(base.ancestors(True))+"; do","for ancestor in "+" ".join(base.ancestors(True)+(ANCHOR,))+"; do")
    old_trees=base.tree_pins(True)
    all_trees=dict(old_trees,**EXTRA_TREES)
    support=base.support_paths(True)+tuple(EXTRA_TREES)
    need(set(all_trees)==set(base.PRODUCT+support),"persistence runtime tree scope mismatch")
    prior="\n".join("          "+meta+"\t"+name for name,meta in sorted(old_trees.items()))
    later="\n".join("          "+meta+"\t"+name for name,meta in sorted(all_trees.items()))
    t=replace(t,prior,later)
    t=replace(t,"git ls-tree HEAD -- "+" ".join(base.PRODUCT+base.support_paths(True))+" | LC_ALL=C sort -k4,4 | cmp - ../trees",
        "git ls-tree HEAD -- "+" ".join(base.PRODUCT+support)+" | LC_ALL=C sort -k4,4 | cmp - ../trees")
    old_inputs="\n".join("          "+row for row in base.pins(repo,parent,True))
    new_inputs="\n".join("          "+row for row in pins(repo,parent,support))
    t=replace(t,old_inputs,new_inputs)
    t=replace(t,"          printf 'SHARE_ROUTE_REGRESSIONS OK\\n' >&3",(
        "          test -z \"$(find ci/share-persistence-draft ci/share-format-matrix ci/duo-files-picker-draft/picker_prepare.py -type l -print)\"\n"
        "          python3 -I -B -m unittest discover -s ci/share-format-matrix -q 3>&-\n"
        "          python3 -I -B -m unittest discover -s ci/share-persistence-draft -q 3>&-\n"
        "          printf 'PERSISTENCE_REGRESSIONS OK\\n' >&3"))
    # Exact isolated preparation test in pre-toolchain on a materialized
    # temporary tree with the original git archive; no native or formal edit.
    clean='          test -z "$(git status --short --untracked-files=all)"'
    prep=[
        '          prep=$(mktemp -d "$temp/persistence-prep.XXXXXXXX")',
        '          git archive HEAD | tar -x -C "$prep"',
        '          (cd "$prep"',
        '            git apply --check --whitespace=error ci/share-route-draft/route.patch',
        '            git apply --whitespace=error ci/share-route-draft/route.patch',
        '            python3 -I -B ci/share-persistence-draft/persistence.py prepare '+route+' 3>&-',
        '          )',
        '          rm -rf -- "$prep"',
        clean,
    ]
    t=replace(t,clean,"\n".join(prep))
    t=replace(t,"bash ci/share-route-draft/run_native.sh "+route,"bash ci/share-persistence-draft/run_persistence.sh "+route)
    # The wrapper already runs the pinned original gate after native success.
    # Remove the base generator's redundant second original gate invocation,
    # replacing only that phase with exact private route/identity binding.
    marker="          phase=ORIGINAL_SAMPLE_GATE\n"
    end="          phase=SEAL\n"
    need(t.count(marker)==t.count(end)==1,"base original gate phase drift")
    before,tail=t.split(marker,1);_,after=tail.split(end,1)
    case=base.GATE_CASES[route]
    bind=[
        "          phase=PERSIST_RECEIPT_BINDING",
        '          if [[ "$result" == pass ]]; then',
        '            if [[ -f citation-proof/run.log && ! -L citation-proof/run.log && -s citation-proof/run.log ]]; then',
        '              python3 -I -B - '+route+' '+case+' '+OBSERVERS[route]+" >> citation-proof/run.log 2>&1 3>&- <<'PERSIST_BIND' || result=fail",
        *["          "+line for line in FINAL_BIND.rstrip("\n").splitlines()],
        '          PERSIST_BIND',
        '            else result=fail; fi',
        "            printf 'PERSIST_RECEIPT_BINDING %s\\n' \"$result\" >&3",
        '          fi',
    ]
    t=before+"\n".join(bind)+"\n"+end+after
    need("run_persistence.sh "+route in t and "ci/d09_original_gate.py --case" not in t and "duo-d09-root-273" in t and t.count("actions/upload-artifact@")==1 and "workflow_dispatch" not in t,"workflow invariant")
    return t

def verify_activation(repo,parent,head,route):
    expected=render(repo,parent,route).encode()
    base=base_generator(repo);base.exact(head)
    _,path,message=ROUTES[route]
    need(git(repo,"show","-s","--format=%P",head).decode().strip()==parent,"wrong direct parent")
    need(git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==message,"wrong trigger message")
    need(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+path,"unexpected activation paths")
    need(base.entry(repo,head,path).startswith("100644 blob "),"activation workflow mode")
    need(git(repo,"show",head+":"+path)==expected,"workflow/experiment bytes drift")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",required=True,type=Path);parser.add_argument("--parent",required=True)
    parser.add_argument("--route",required=True,choices=ROUTES);parser.add_argument("--verify-head")
    args=parser.parse_args()
    if args.verify_head:
        verify_activation(args.repo,args.parent,args.verify_head,args.route)
        print("PERSISTENCE_WORKFLOW_SCOPE_ONLY_OK")
    else:sys.stdout.write(render(args.repo,args.parent,args.route))
if __name__=="__main__":main()
