"""Distinct dormant Group39-B V3 physical scratch/early diagnostics outer."""
import argparse,hashlib,importlib.util,re,subprocess as sp
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE="1330d05dc4cbc3d63e81a86f839b38b64736ebd6"
TREE="928c52c181cf0e163036487a1fdc38f0cc992df9"
BASE_PARENT="226cae75d6d1144993e5d08d6ae1812d5e6ab1ea"
OLD=".github/workflows/duo-combined39-d01-e01-e04-e05-host-closure-v2.yml"
OLD_SHA="15e916ea77598f3a9d9c9dffdd61a5c1c271867d57776f86ecee0f12eff6cc86"
NEW=".github/workflows/duo-combined39-d01-e01-e04-e05-host-closure-v3.yml"
GEN="ci/combined39-b-host-closure-workflow-draft/generate.py"
GEN_SHA="277cebfb33b0c0d5a3f42a76e782098df0c1e4dd6f7f0b6b77938c4d098dafb5"
GEN_REF="1681d9a7f96f2140b8087506990a01962f809b47"
GEN_TREE="7e715d25ae60f943b692efad0fc02ee70b225624"
BOOT_SHA="2c496197eafc14d64a58978945d6d4238711d4013811382fdcc693269cf23c4a"
MESSAGE="Compile exact combined 39 D01 E01 E04 E05 with physical scratch and early diagnostics V3 [duo-combined39-d01-e01-e04-e05-host-closure-v3]"
OUTER="COMBINED39_D01_E01_E04_E05_HOST_CLOSURE_V3_STRICT_COMPILE_OK"
DEPTH=512
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=90)
def blob(ref,p):
    need(re.fullmatch(rb"100(?:644|755) blob [0-9a-f]{40}\t"+re.escape(p.encode())+rb"\0",git("ls-tree","-z",ref,"--",p)) is not None,"exact tracked blob "+p)
    return git("show",ref+":"+p)
def once(t,a,b,count=1):
    need(t.count(a)==count,"exact template drift "+a[:90]);return t.replace(a,b)
def block(t,start,end):
    need(t.count(start)==t.count(end)==1,"exact template block");a=t.index(start)+len(start);b=t.index(end,a);return t[:a],t[a:b],t[b:]
def render(parent):
    need(re.fullmatch("[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    for r,tr in ((BASE,TREE),(GEN_REF,GEN_TREE)):
        git("merge-base","--is-ancestor",r,parent);need(git("rev-parse",r+"^{tree}").decode().strip()==tr,"exact V2 activation/outer freeze")
    need(sha(blob(BASE,OLD))==sha(blob(parent,OLD))==OLD_SHA,"exact failed actual V2 outer")
    path=Path(GEN);need(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and sha(path.read_bytes())==sha(blob(parent,GEN))==sha(blob(GEN_REF,GEN))==GEN_SHA,"exact prior generator")
    folder=GEN.rsplit("/",1)[0];need(git("ls-tree","-r",parent,"--",folder)==git("ls-tree","-r",GEN_REF,"--",folder),"exact prior outer package")
    spec=importlib.util.spec_from_file_location("exact_v2",path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original,_,_=m.render(BASE_PARENT)
    need(original.encode()==blob(BASE,OLD),"V2 exact actual source reproduction")
    m.NEW=NEW;m.MESSAGE=MESSAGE;m.OUTER_MARKER=OUTER
    t,pins,values=m.render(parent)
    need(len(pins)==169 and OLD not in pins and GEN not in pins,"exact old pins")
    pins={**pins,OLD:OLD_SHA,GEN:GEN_SHA}
    a,_,b=block(t,"          cat > ../inputs <<'END'","          END\n          printf")
    t=a+"\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items()))+b
    for r in (BASE,GEN_REF):values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=DEPTH,"bounded depth512")
    a,_,b=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY")
    t=a+"\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())+b
    boot=(HERE/"bootstrap.txt").read_bytes();need(sha(boot)==BOOT_SHA,"exact private stage handler source")
    a,_,b=block(t,"          phase=INPUTS\n","          git init -q repo\n")
    t=a[:-len("          phase=INPUTS\n")]+boot.decode()+b
    t=once(t,"name: Combined 39 D01 E01 E04 E05 host closure V2 compile","name: Combined 39 D01 E01 E04 E05 host closure V3 compile")
    t=once(t,"          # BEGIN PINNED BASELINE ANCESTRY","          done_stage\n          stage ANCESTRY\n          # BEGIN PINNED BASELINE ANCESTRY")
    t=once(t,"          # END PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY\n          done_stage\n          stage PINS")
    t=once(t,"          shasum -a 256 -c ../inputs","          shasum -a 256 -c ../inputs\n          done_stage\n          stage PACKAGE_TREES")
    first="          python3 -I -B ci/combined39-d01-e01-e04-e05-compile-draft/test_run.py . -q"
    t=once(t,first,'          test "$(git rev-parse '+BASE+'^{tree})" = "'+TREE+'"\n          test "$(git rev-parse '+GEN_REF+'^{tree})" = "'+GEN_TREE+'"\n          git ls-tree -r HEAD -- '+folder+' | cmp - <(git ls-tree -r '+GEN_REF+' -- '+folder+')\n          done_stage\n          stage GROUP_REGRESSIONS\n'+first)
    second="          python3 -B ci/e05-reading-window-closure-draft/test_run.py . -q"
    t=once(t,second,"          done_stage\n          stage CLOSURE_REGRESSIONS\n"+second)
    check="          python3 -I -B ci/e05-reading-window-closure-draft/run.py group39-b check"
    t=once(t,check,"          done_stage\n          stage SOURCE_CHECK\n"+check)
    t=once(t,"          phase=PREPARE\n","          done_stage\n          stage PREPARE\n")
    start="          phase=ENCRYPTOR\n";end="          phase=FIXTURES_AND_COMPILE\n"
    a,oldage,b=block(t,start,end);need("age-v1.3.1-darwin-arm64.tar.gz" in oldage and "v1.3.1" in oldage,"exact original verified age")
    t=a[:-len(start)]+"          done_stage\n          trap 'printf \"%s FAIL\\n\" \"$phase\" >&3' ERR\n"+b
    t=t.replace("combined39-b-host-closure-v2-transfer","combined39-b-host-closure-v3-transfer").replace("combined39-b-host-closure-v2-failed","combined39-b-host-closure-v3-failed")
    t=once(t,"combined39-b-host-closure-v2-strict-compile-diagnostics-","combined39-b-host-closure-v3-strict-compile-diagnostics-")
    need(len(pins)==171 and t.count("group39-b compile --ref")==1 and t.count("age-v1.3.1-darwin-arm64.tar.gz")==1 and "--depth=512" in t and "simctl" not in t and "workflow_dispatch" not in t,"exact one compile, unchanged gates")
    return t,pins,values
def verify(parent,head):
    t,_,_=render(parent)
    need(re.fullmatch("[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent,"exact direct parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head).decode().strip()=="A\t"+NEW and git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==t.encode(),"exact single child workflow")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"outside source output")
    p=out/NEW;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("x") as f:f.write(t)
    print("COMBINED39_B_HOST_CLOSURE_V3",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("COMBINED39_B_HOST_CLOSURE_V3_WORKFLOW_SCOPE_ONLY_OK")
    else:need(a.out is not None,"output mode required");build(a.parent,a.out)
