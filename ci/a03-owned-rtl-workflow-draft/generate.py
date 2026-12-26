"""Dormant exact source-bound owned RTL one-case workflow; never activates."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
SOURCE="ci/a03-owned-rtl-native-draft";RUNNER="ci/a03-owned-rtl-runner-draft"
SOURCE_REF="ac965b7962da917ba29104f6d65e7930de632ea6";SOURCE_TREE="9149b04ab0b55254967f0b94120b6ef3b4770af2"
SOURCE_ANCHOR="7c36343c3d39267d6c605fa9ceb74d2f65502483"
FROZEN="d29614dc33e13cd942c7c51e0afd39724de86fcf";TREE="9643a43e0a1d57e7ddc359cd5e83e52872d518a1"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
TEMPLATE=".github/workflows/duo-cancel-decoder-preflight-d09.yml"
TEMPLATE_REF="49bc6211b649a41dc9ed384cc3e3fc84e9b712ca";TEMPLATE_PARENT="5879c5e2b86a906a3effada268d71f5e260630ec"
TEMPLATE_SHA="003683a9531c224fe50e1d6c4b6b9a985081ef499e8dc785b2f59c05fb7ad6e1"
OLD_GEN="ci/combined35-workflow-draft/build_wiring.py";OLD_GEN_SHA="834aca476fac8a3b0e88817ff9a20654391882570b7b514f485142fe4a965d41"
NEW=".github/workflows/duo-a03-owned-rtl-files-native.yml"
MESSAGE="Verify actual imported TXT RTL toolbar with strict original receipt [duo-a03-owned-rtl-files-native]"
TITLE="A03 actual imported TXT RTL toolbar and strict original receipt"
CASE="DuoReaderUITests/A03OwnedRTLTests/testActualFilesOwnedRTLToolbar"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
PINS={
TEMPLATE:TEMPLATE_SHA,OLD_GEN:OLD_GEN_SHA,
SOURCE+"/A03OwnedRTLTests.swift":"d8fa94b6a7593e2c2078139dcb120a214d2e9d4310f6516673a9b2ff14f99921",
SOURCE+"/OwnedRTLHelpers.swift.in":"a994494268f26f16ed455fe4054533a76e9642258ead2af36dd01eb847123078",
SOURCE+"/OwnedRTLTail.swift.in":"455c4acfaa8fc81126b85bb55af8dd9c3e40f2a0c5c1c839541e57a5fd9d2922",
SOURCE+"/README.md":"965365b155ec483a61072c18ffc817a0f7fea5c5083e00c1006ff3b27e322952",
SOURCE+"/host.py":"ee22524c33f9ca0d1655a164bb24a921905fc4a077becd2832b901d9c65b119c",
SOURCE+"/manifest.json":"5df16240b51423e1ab5a7a9b1b67d12ef811e7d504075fe2ce06195d96589754",
SOURCE+"/source.py":"d978fb307c54225482b5ad6e2b81aa9409e379f7f9630c5e0e60f332fae5c947",
SOURCE+"/test_candidate.py":"12c404e801f155fc385998136abec321d62ebabc9c71175f017e79e4512c3998",
RUNNER+"/README.md":"c71d3afb4b5f703d1921791129e45d2f609491a57076762c80eda5ff1ab8c8f9",
RUNNER+"/native.py":"fbe51923adc7cfbbb19f0306daf803f389320854f08160b043b933ac0c5192d2",
RUNNER+"/run-and-seal.sh":"fcecfa22a1bba1004a8c65f688313881c4f5179c106f29f96ed18336923b6047",
RUNNER+"/run.sh":"8a4885500cae0edfc39fbfc9adb5bc021622abee2d6ec5306925fc1ec530009b",
RUNNER+"/test_native.py":"7233dff8ae590b6ee66677db07e975fd5b992a7170a1448b733bf2be8aee340f",
"ci/test_d09_original_gate.py":"b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
"ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=90)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(ref,p):
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",git("ls-tree","-z",ref,"--",p)) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def replace(t,a,b,count=1):
    need(t.count(a)==count,"exact actual template drift "+a[:60]);return t.replace(a,b)
def load(ref,p,name):
    raw=blob(ref,p);need(sha(raw)==PINS[p],"exact immutable generator/adapter")
    m=types.ModuleType(name);m.__file__=p;exec(compile(raw,p,"exec"),m.__dict__);return m
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) is not None and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","full generator history required")
    need(not git("ls-tree",parent,"--",NEW) and not git("log","--format=%H",FROZEN+".."+parent,"--",NEW),"distinct native workflow already exists or was activated")
    need(not git("log","--format=%H","-G",RUNNER+"/run-and-seal.sh|"+CASE,FROZEN+".."+parent,"--",".github/workflows"),"later same owned RTL case workflow history")
    for ref,tree in ((SOURCE_REF,SOURCE_TREE),(FROZEN,TREE)):
        need(git("show","-s","--format=%T",ref).decode().strip()==tree,"exact frozen tree")
        git("merge-base","--is-ancestor",ref,parent)
    need(not git("diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal product drift")
    for p,h in PINS.items():
        ref=FROZEN if p.startswith(RUNNER+"/") else SOURCE_REF
        need(sha(blob(parent,p))==h==sha(blob(ref,p)),"exact frozen input drift "+p)
    trees={d:git("ls-tree","-r",ref,"--",d) for d,ref in ((SOURCE,SOURCE_REF),(RUNNER,FROZEN))}
    for d,tree in trees.items():need(tree==git("ls-tree","-r",parent,"--",d),"exact package tree drift "+d)
    # Reuse exact prior full combined35 transitive source/host pins and
    # bounded ancestry; no old compiler workflow generated/activated.
    old=load(parent,OLD_GEN,"reviewed_combined35_outer");old.NEW=NEW
    _,pins,values=old.render(parent);need(len(pins)==114,"exact frozen combined35 input scope")
    source=load(parent,SOURCE+"/source.py","reviewed_owned_source")
    native=load(parent,RUNNER+"/native.py","reviewed_owned_native")
    need(source.CASE==native.CASE==CASE and native.FREEZE==SOURCE_REF and native.TREE==SOURCE_TREE and source.BASE==SOURCE_ANCHOR,"exact owned native identity")
    need(native.CAPTURE=={"ci/record_shelf76.py":"e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02","ci/phone_decode.swift":"8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"},"exact capture/decoder source")
    m=json.loads(blob(parent,SOURCE+"/manifest.json"));need(len(m["initial"])==len(m["final"])==38 and m["case"]==CASE,"exact source/test map")
    for group in (PINS,source.PINS,native.PINS):
        for p,h in group.items():
            freeze=FROZEN if p.startswith(RUNNER+"/") else SOURCE_REF
            need((p not in pins or pins[p]==h) and sha(blob(parent,p))==h==sha(blob(freeze,p)),"transitive source input drift "+p);pins[p]=h
    need(len(pins)==152,"exact full transitive input scope")
    for r in (SOURCE_ANCHOR,SOURCE_REF,FROZEN,TEMPLATE_REF):
        git("merge-base","--is-ancestor",r,parent);values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    raw=blob(TEMPLATE_REF,TEMPLATE);need(sha(raw)==TEMPLATE_SHA,"actual prior native template")
    t=raw.decode()
    t=replace(t,"name: D09 fresh double cancellation with exact precompiled HEVC decoder on iPhone 17","name: "+TITLE)
    t=replace(t,TEMPLATE,NEW,3);t=replace(t,TEMPLATE_PARENT,parent,3)
    t=replace(t,"Verify fresh double cancellation with precompiled exact HEVC decoder [duo-cancel-decoder-preflight]",MESSAGE)
    t=replace(t,"timeout-minutes: 60","timeout-minutes: 100")
    t=t.replace("d09-transfer","a03-owned-rtl-transfer").replace("d09-failed","a03-owned-rtl-failed").replace("$RUNNER_TEMP/d09.","$RUNNER_TEMP/a03-owned-rtl.")
    t=replace(t,"name: d09-cancel-decoder-preflight-","name: a03-owned-rtl-files-")
    start="          cat > ../inputs <<'END'\n";end="          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n"
    need(t.count(start)==t.count(end)==1,"exact source preflight boundaries")
    before,tail=t.split(start,1);_,after=tail.split(end,1)
    rows=["# BEGIN PINNED BASELINE ANCESTRY"]
    for r,n in values.items():rows.extend([f"git cat-file -e {r}^{{commit}}",f"git merge-base --is-ancestor {r} HEAD",f'test "$(git rev-list --count {r}..HEAD)" = "{n+1}"'])
    rows.extend(["# END PINNED BASELINE ANCESTRY",f'test "$(git rev-parse {SOURCE_REF}^{{tree}})" = "{SOURCE_TREE}"',f'test "$(git rev-parse {FROZEN}^{{tree}})" = "{TREE}"',
                 f'printf "%s\\n" "{NEW}" > ../allow',
                 'git diff --name-only "$base" HEAD | LC_ALL=C sort | cmp - ../allow',
                 f'test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "{NEW}"',
                 f'test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644',
                 'test -z "$(git diff --name-only --diff-filter=DRT "$base" HEAD)"',
                 f"git diff --quiet {BASE} HEAD -- DuoReader Config Share DuoReaderUITests project.yml","cat > ../inputs <<'INPUTS'"])
    rows.extend(f"{h}  {p}" for p,h in sorted(pins.items()))
    rows.extend(["INPUTS","shasum -a 256 -c ../inputs"])
    for i,(d,tree) in enumerate(trees.items()):
        marker=f"A03_OWNED_TREE_{i}"
        rows.append(f"cat > ../tree-{i} <<'{marker}'");rows.extend(tree.decode().splitlines());rows.extend([marker,f"git ls-tree -r HEAD -- {d} | cmp - ../tree-{i}",f'test -z "$(find {d} -type l -print)"'])
    rows.extend([f"python3 -I -B {SOURCE}/test_candidate.py . -q 3>&-",
                 f"python3 -B {RUNNER}/test_native.py . -q 3>&-",
                 "printf 'A03_OWNED_SOURCE_RUNNER_REGRESSIONS OK\\n' >&3",
                 "phase=CANDIDATE",'git worktree add --detach ../a03-owned-prepare "$GITHUB_SHA" 3>&-',
                 f'(cd ../a03-owned-prepare && python3 -I -B {SOURCE}/source.py check --ref "$GITHUB_SHA" && python3 -I -B {SOURCE}/source.py prepare --ref "$GITHUB_SHA" && python3 -I -B {RUNNER}/native.py capture --ref "$GITHUB_SHA") > ../prepare.log 2>&1 3>&-',
                 'test "$(grep -xc \'A03_OWNED_RTL_SOURCE_ONLY_PREPARE OK\' ../prepare.log)" = 1',
                 'test "$(grep -c \'^A03_OWNED_CAPTURE_SOURCE \' ../prepare.log)" = 1',
                 'git worktree remove --force ../a03-owned-prepare 3>&-','test -z "$(git status --short --untracked-files=all)"',
                 "printf 'A03_OWNED_EXACT_SOURCE_SCOPE 38_PRODUCT_OBSERVER_TEST_2_CAPTURE OK\\nCANDIDATE OK\\n' >&3"])
    t=before+"".join("          "+x+"\n" for x in rows)+end+after
    # Preserve exact known toolchain, runtime and verified age archive
    # setup. The sealed wrapper owns native+original gate+stream only once.
    oldstart="          phase=NATIVE\n";oldend="      - name: Transfer one ciphertext\n"
    need(t.count(oldstart)==t.count(oldend)==1,"exact native seal boundary")
    head,tail=t.split(oldstart,1);_,steps=tail.split(oldend,1)
    body='''          phase=NATIVE_AND_SEAL
          test "$RECIPIENT" = "RECIPIENT_PIN"
          cipher="$RUNNER_TEMP/a03-owned-rtl-transfer/object.age"
          result=pass
          account="$(/usr/bin/id -un)"
          test -n "$account"
          env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" \\
            LANG=en_US.UTF-8 USER="$account" LOGNAME="$account" DEVELOPER_DIR="$DEVELOPER_DIR" \\
            GIT_TERMINAL_PROMPT=0 bash RUNNER_PIN/run-and-seal.sh "$GITHUB_SHA" "$GITHUB_RUN_ID" "$temp/age.tgz" "$cipher" > ../sealed.log 2>&1 3>&- || result=fail
          test -s "$cipher" && test -f "$cipher" && test ! -L "$cipher"
          digest="$(shasum -a 256 "$cipher" | cut -d' ' -f1)"
          test "$(grep -xc "A03_OWNED_SEALED $result $digest" ../sealed.log)" = 1
          if [[ "$result" == fail ]]; then touch "$RUNNER_TEMP/a03-owned-rtl-failed"; fi
          printf 'A03_OWNED_NATIVE_OUTCOME %s\\n' "$result" >&3
          printf 'SEALED %s\\nSEAL OK\\n' "$digest" >&3
'''.replace("RECIPIENT_PIN",RECIPIENT).replace("RUNNER_PIN",RUNNER)
    t=head+body+oldend+steps
    need(t.count("github.run_attempt == '1'")==1 and t.count("bash "+RUNNER+"/run-and-seal.sh")==1 and "python3 -I -B ci/d09/seal.py" not in t and "workflow_dispatch" not in t and "secrets." not in t and "run.py compile" not in t,"one native/receipt scope")
    return t,pins,values
def verify(parent,head):
    t,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) is not None and git("show","-s","--format=%P",head).decode().strip()==parent,"exact child parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact one-workflow addition")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==t.encode(),"exact workflow bytes/mode")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve();need(out!=repo and repo not in out.parents,"output outside checkout")
    p=out/NEW;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("x") as f:f.write(t)
    print("A03_OWNED_RTL_NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("A03_OWNED_RTL_SCOPE_ONLY_OK")
    else:need(a.out is not None,"outside destination required");build(a.parent,a.out)
