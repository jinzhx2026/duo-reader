#!/usr/bin/env python3
"""Dormant generator: stdout only, exact-parent one-workflow activation, no dispatch."""
import argparse, hashlib, re, subprocess, sys
from pathlib import Path

BASELINE="faa576d4cabbb383374537def9d80f13fcb839b8"
FORMAL="1cede001a6f0767e31b81f4980e47b206ff31c60"
COMBINED="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
TEMPLATE=".github/workflows/duo-txt-combined-d09.yml"
TEMPLATE_SHA="ebf230ef4adea7ff1fcf182aaf6bb7e5ba6084914c5d6d66200253f87c9392b9"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
PATCH_SHA="03b95d493238d00ba55bb4283a0d84c32925eae6c9f555efa5a7ad2e35114762"
SEAL_SHA="906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f"
PRODUCT=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
SUPPORT=("ci/share-route-draft","ci/d09","ci/epub-d09","ci/format-candidates",
         "ci/start-ab","ci/record_shelf76.py","ci/record_phone_layout.py",
         "ci/phone_decode.swift","ci/compile_inner_ticks.py","ci/record_duo.py")
TREES={
"Config":"040000 tree 31635d163fc451855eac1e77326705614c9f8878",
"DuoReader":"040000 tree 8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77",
"DuoReaderUITests":"040000 tree 94ea71ebeeb7c80da0c5053796b2222889d59a48",
"Share":"040000 tree 61fabad13dfece066b15583141b9cd2165f5cc26",
"project.yml":"100644 blob 47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94",
"ci/compile_inner_ticks.py":"100644 blob 105c2cbfe901b17bc664a775c06034564138adb3",
"ci/d09":"040000 tree 74b0acbe30994845be0ed1e630e76830f85a459e",
"ci/epub-d09":"040000 tree 7a0d0f59686ac1ba4b60576e810dda5e9ed005a3",
"ci/format-candidates":"040000 tree d778120763098a908272064a19fada28c04c5e3d",
"ci/phone_decode.swift":"100644 blob 7aab77b2a2459fe52e7150c305a8b7f1f5dc1d71",
"ci/record_phone_layout.py":"100644 blob e10ad1c1163310e4a22a5847fb48140349be2ba1",
"ci/record_shelf76.py":"100644 blob 20f2c5a6b995672ef16714f24739707740ab85f4",
"ci/record_duo.py":"100644 blob a293623ded4bd53fc49910a5a85d580b5f0ad421",
"ci/share-route-draft":"040000 tree 61d44bc163b735223cb94d16af3a373b38c6bd3b",
"ci/start-ab":"040000 tree 3d3b8a8f367b1ed2afb4c21d0d546757c4bf87fe",
}
ROUTES={
"share":("D09 actual Files Share and reader on iPhone 17",".github/workflows/duo-share-native-d09.yml","Verify actual Files Share typed route on iPhone 17 [duo-share-native]"),
"open":("D09 actual Files Open With and reader on iPhone 17",".github/workflows/duo-os-open-native-d09.yml","Verify actual OS Open With route on iPhone 17 [duo-os-open-native]"),
}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args],timeout=60)
def exact(value):
    require(re.fullmatch("[0-9a-f]{40}",value) is not None,"exact full SHA required")
def digest(data): return hashlib.sha256(data).hexdigest()
def entry(repo,ref,path): return git(repo,"ls-tree",ref,"--",path).decode().strip()
def validate_parent(repo,parent):
    exact(parent)
    require(git(repo,"rev-parse","--verify",parent+"^{commit}").decode().strip()==parent,"not exact commit")
    for ancestor in (BASELINE,FORMAL,COMBINED): git(repo,"merge-base","--is-ancestor",ancestor,parent)
    require(int(git(repo,"rev-list","--count",COMBINED+".."+parent))<120,"checkout depth insufficient")
    require(set(TREES)==set(PRODUCT+SUPPORT),"scope pin mismatch")
    for path,meta in TREES.items():
        expected=meta+"\t"+path
        require(entry(repo,BASELINE,path)==expected and entry(repo,parent,path)==expected,"reviewed input drift: "+path)
    require(not git(repo,"diff","--name-only",FORMAL,parent,"--",*PRODUCT),"formal product drift")
    for path,sha in (("ci/share-route-draft/route.patch",PATCH_SHA),("ci/d09/seal.py",SEAL_SHA)):
        require(digest(git(repo,"show",parent+":"+path))==sha,"critical hash drift "+path)
def pins(repo,parent):
    result=[]
    for row in git(repo,"ls-tree","-r",parent,"--",*SUPPORT).decode().splitlines():
        meta,path=row.split("\t")
        require(meta.startswith(("100644 blob ","100755 blob ")) and re.fullmatch(r"[A-Za-z0-9_./-]+",path),"unsafe support tree")
        result.append(digest(git(repo,"show",parent+":"+path))+"  "+path)
    return result
def status(repo,parent,path):
    old=entry(repo,parent,path)
    if not old: return "A"
    require(old.startswith("100644 blob "),"unsafe existing workflow")
    return "M"
def replace_once(t,old,new):
    require(t.count(old)==1,"template drift: "+old[:40])
    return t.replace(old,new,1)
def render(repo,parent,route):
    validate_parent(repo,parent)
    title,path,message=ROUTES[route]
    old=git(repo,"show",BASELINE+":"+TEMPLATE)
    require(digest(old)==TEMPLATE_SHA,"template pin drift")
    t=old.decode()
    require(t.count(RECIPIENT)==1,"recipient drift")
    t=replace_once(t,"name: D09 integrated TXT local Files import and reader on iPhone 17","name: "+title)
    t=t.replace(TEMPLATE,path)
    t=t.replace("7977e5f2c79fb308e3e6f9e84f1b0f2767e7f4b0",parent)
    t=replace_once(t,"Retry integrated TXT after unassigned free Mac [duo-txt-combined-retry]",message)
    t=replace_once(t,"--depth=64","--depth=128")
    beginning="          cat > ../inputs <<'END'\n"
    end="          phase=CANDIDATE\n"
    require(t.count(beginning)==1 and t.count(end)==1,"input guard drift")
    before,body=t.split(beginning,1)
    _,after=body.split(end,1)
    # Entire reviewed input scope tree pins + independent SHA-256 every support blob.
    lines=[
        "test \"$(git diff --no-renames --name-status \"$base\" HEAD --)\" = \"$(printf '%s\\t%s' "+status(repo,parent,path)+" "+path+")\"",
        "test \"$(git ls-tree HEAD -- "+path+" | cut -d' ' -f1)\" = 100644",
        "git diff --quiet "+FORMAL+" HEAD -- "+" ".join(PRODUCT),
        "git merge-base --is-ancestor "+BASELINE+" HEAD",
        "git merge-base --is-ancestor "+COMBINED+" HEAD",
        "cat > ../trees <<'TREE_PINS'",
        *[meta+"\t"+name for name,meta in sorted(TREES.items())],
        "TREE_PINS",
        "git ls-tree HEAD -- "+" ".join(PRODUCT+SUPPORT)+" | LC_ALL=C sort -k4,4 | cmp - ../trees",
        "cat > ../inputs <<'INPUTS'",*pins(repo,parent),"INPUTS",
        "shasum -a 256 -c ../inputs",
        "test -z \"$(find ci/share-route-draft ci/d09 ci/epub-d09 ci/format-candidates ci/start-ab -type l -print)\"",
        "python3 -I -B -m unittest discover -s ci/share-route-draft -q 3>&-",
        "python3 -I -B -m unittest discover -s ci/d09 -q 3>&-",
        "python3 -I -B -m unittest discover -s ci/format-candidates -q 3>&-",
        "printf 'SHARE_ROUTE_REGRESSIONS OK\\n' >&3",
    ]
    t=before+"".join("          "+line+"\n" for line in lines)+end+after
    t=replace_once(t,"          test -z \"$(git status --short --untracked-files=all)\"","          python3 -I -B ci/share-route-draft/check_route.py --root . 3>&-\n          test -z \"$(git status --short --untracked-files=all)\"")
    t=replace_once(t,"          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer","          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n          if [[ ! -d \"$DEVELOPER_DIR\" ]]; then\n            export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer\n          fi")
    t=replace_once(t,"bash ci/d09/run.sh --combined-hevc",f"bash ci/share-route-draft/run_native.sh {route}")
    t=replace_once(t,"name: d09-txt-",f"name: d09-{route}-")
    require("duo-d09-root-273" in t and "cancel-in-progress: false" in t and "workflow_dispatch" not in t and "secrets." not in t,"workflow invariant")
    return t
def verify_activation(repo,parent,head,route):
    expected=render(repo,parent,route).encode()
    exact(head)
    _,path,message=ROUTES[route]
    require(git(repo,"show","-s","--format=%P",head).decode().strip()==parent,"wrong direct parent")
    require(git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==message,"wrong message")
    require(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()==status(repo,parent,path)+"\t"+path,"unexpected activation paths")
    require(entry(repo,head,path).startswith("100644 blob "),"activation mode drift")
    require(git(repo,"show",head+":"+path)==expected,"workflow bytes drift")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--parent",required=True)
    p.add_argument("--route",choices=ROUTES,required=True)
    p.add_argument("--verify-head")
    a=p.parse_args()
    if a.verify_head:
        verify_activation(a.repo,a.parent,a.verify_head,a.route)
        print("SHARE_WORKFLOW_SCOPE_ONLY_OK")
    else: sys.stdout.write(render(a.repo,a.parent,a.route))
if __name__=="__main__": main()
