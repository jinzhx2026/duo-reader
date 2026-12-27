"""Exact DOCX semantic outer successor; only history depth + distinct activation guard."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
DIR="ci/docx-anchor-semantic-depth512-workflow-draft"
OLD="ci/docx-anchor-semantic-workflow-draft"
NATIVE="ci/docx-anchor-native-draft"
PICKER="ci/docx-anchor-picker-draft"
NEW=".github/workflows/duo-docx-anchor-semantic-depth512-d09.yml"
MESSAGE="Verify actual long DOCX nonzero restoration with semantic Files picker depth512 [duo-docx-anchor-semantic-depth512]"
REVIEW="447875c01edfb0a65b9e95f2689c6d0b5672a11b"
FREEZES={
 "d130d7abb8e4255628f0dc52fdbb28b21621f567":"34179f2203ffa8b662a51e181d95436b34918a46",
 "ddc343e7588b15163ce095b8be16c9a2234762ca":"a29f49d278fa0dd6fcdf6990e9bc154d10ad9c31",
 "421f73f63f5ad531c511569b5dc46d522f74d2c5":"ec81f00a369d7f816df7e58030115e4d7096aef0",
 REVIEW:"955cac01d423d236ecb9be16f9cca0d59ec52a7e",
}
PACKAGES={OLD:"d130d7abb8e4255628f0dc52fdbb28b21621f567",NATIVE:"421f73f63f5ad531c511569b5dc46d522f74d2c5",PICKER:"ddc343e7588b15163ce095b8be16c9a2234762ca"}
GEN=OLD+"/build_wiring.py";GEN_SHA="033055ade42a4779e80bcfbda06b1cd2964901b46952a5b28e50fd966eb3f1d2"
BASE_GEN=NATIVE+"/build_wiring.py";BASE_SHA="57e9233dff6144464494392c4415654cdfc6e912d0c781e530f266caaa9b66c3"
FILES=("README.md","generate.py","test_wiring.py")
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*args):return sp.check_output(["git","--no-replace-objects",*args],timeout=120)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(ref,path):
    row=git("ls-tree",ref,"--",path).decode().strip()
    need(re.fullmatch(r"100(?:644|755) blob [0-9a-f]{40}\t"+re.escape(path),row),"exact tracked regular path "+path)
    return git("show",ref+":"+path)
def once(text,old,new,count=1):
    need(text.count(old)==count,"exact reviewed template anchor "+old[:72]);return text.replace(old,new)
def module(raw,p,name):
    m=types.ModuleType(name);m.__file__=str(Path(p).resolve());exec(compile(raw,m.__file__,"exec"),m.__dict__);return m
def render(parent):
    need(re.fullmatch("[0-9a-f]{40}",parent) and git("rev-parse",parent+"^{commit}").decode().strip()==parent and git("rev-parse","--is-shallow-repository").strip()==b"false","exact full-history parent")
    need(not git("ls-tree",parent,"--",NEW),"fresh depth512 workflow")
    for ref,h in FREEZES.items():
        need(git("rev-parse",ref+"^{tree}").decode().strip()==h,"exact official/observed source tree");git("merge-base","--is-ancestor",ref,parent)
    need(not git("log","--format=%H","-G","docx-anchor-semantic-workflow-draft/run.py",PACKAGES[OLD]+".."+parent,"--",".github/workflows"),"prior long DOCX actual activation; review before new run")
    for d,f in PACKAGES.items():
        need(git("ls-tree","-r",parent,"--",d)==git("ls-tree","-r",f,"--",d),"exact frozen package "+d)
        for p in git("ls-tree","-r","--name-only",parent,"--",d).decode().splitlines():
            need(Path(p).read_bytes()==blob(parent,p),"exact frozen local package "+p)
    oldraw=blob(parent,GEN);baseraw=blob(parent,BASE_GEN)
    need(sha(oldraw)==GEN_SHA and sha(baseraw)==BASE_SHA,"exact old two renderer sources")
    old=module(oldraw,GEN,"reviewed_semantic")
    original_loader=old.old_generator
    derived=once(baseraw.decode(),"for n in (128,256)","for n in (512,)")
    need(derived.replace("for n in (512,)","for n in (128,256)")==baseraw.decode(),"only reviewed depth ceiling transform")
    def depth_loader(ref):
        checked=original_loader(ref)
        need(checked.__file__ and sha(Path(checked.__file__).read_bytes())==BASE_SHA,"old generator exact validation retained")
        return module(derived,BASE_GEN,"reviewed_native_depth512")
    old.old_generator=depth_loader
    text=old.render(parent)
    need(text.count("--depth=512 ")==1 and "--depth=256 " not in text,"actual fixed512 rendered")
    old_pins={p:h for h,p in re.findall(r"(?m)^          ([0-9a-f]{64})  ([A-Za-z0-9_/.-]+)$",text)}
    need(len(old_pins)==93 and old_pins[GEN]==GEN_SHA and old_pins[BASE_GEN]==BASE_SHA,"all exact old93 inputs preserved")
    own=git("ls-tree","-r","--name-only",parent,"--",DIR).decode().splitlines()
    need(set(own)=={DIR+"/"+n for n in FILES},"exact depth successor source inventory")
    additions={}
    for p in own:
        raw=blob(parent,p);need(Path(p).read_bytes()==raw and p not in old_pins,"exact new independent source");additions[p]=sha(raw)
    # Only outer identity, full exact source bound and new history depth.
    text=once(text,old.NEW,NEW,3);text=once(text,old.MESSAGE,MESSAGE,2)
    text=once(text,"name: D09 actual long DOCX nonzero restoration with exact semantic Files picker","name: D09 actual long DOCX nonzero restoration semantic Files (depth512)")
    text=once(text,"name: d09-docx-anchor-semantic-","name: d09-docx-anchor-semantic-depth512-")
    # Keep native runner, gates, original proof and seal body byte-exact.
    native_marker="          phase=NATIVE\n";transfer_marker="      - name: Transfer one ciphertext\n"
    native_old=text.split(native_marker,1)[1].split(transfer_marker,1)[0]
    # Existing exact ancestry checks are kept; add official frozen source checks
    # and parent review ancestor counts without replacing the old seven.
    anchors=""
    for f,h in FREEZES.items():
        count=int(git("rev-list","--count",f+".."+parent))+1
        need(count+1<=512,"new fixed512 bound exceeded")
        anchors+=f'          git cat-file -e {f}^{{commit}}\n          git merge-base --is-ancestor {f} HEAD\n          test "$(git rev-list --count {f}..HEAD)" = "{count}"\n          test "$(git rev-parse {f}^{{tree}})" = "{h}"\n'
    text=once(text,"          # END PINNED BASELINE ANCESTRY",anchors+"          # END PINNED BASELINE ANCESTRY")
    text=once(text,"          END\n          printf","".join("          "+h+"  "+p+"\n" for p,h in sorted(additions.items()))+"          END\n          printf")
    guard='          test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "'+NEW+'"\n'
    text=once(text,guard,guard+f'          test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644\n          test "$(git rev-parse HEAD:ci)" = "{git("rev-parse",parent+":ci").decode().strip()}"\n')
    text=once(text,'          export GIT_TERMINAL_PROMPT=0\n','          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1\n')
    need(text.split(native_marker,1)[1].split(transfer_marker,1)[0]==native_old,"exact unchanged semantic native + seal tail")
    need(text.count("actions/upload-artifact@")==1 and text.count("python3 -I -B "+OLD+"/run.py 3>&-")==1 and text.count("D09 ORIGINAL SAMPLE GATE OK ")==1 and "workflow_dispatch" not in text,"one exact unchanged native lane")
    return text,{**old_pins,**additions}
def verify(parent,head):
    text,_=render(parent)
    need(re.fullmatch("[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent and git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact child identity")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW and git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==text.encode(),"exact new path/mode/render bytes")
def build(parent,out):
    text,pins=render(parent);root=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve();out=out.resolve()
    need(out!=root and root not in out.parents,"external output only")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(text)
    print("DOCX ANCHOR DEPTH512",parent,len(pins),sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"choose one mode");verify(a.parent,a.verify_head);print("DOCX ANCHOR DEPTH512 SCOPE ONLY OK")
    else:need(a.out is not None,"external output required");build(a.parent,a.out)
