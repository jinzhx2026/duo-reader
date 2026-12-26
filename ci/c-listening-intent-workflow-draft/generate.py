"""Dormant exact source-bound C listening intent one-case workflow; never activates."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
SOURCE="ci/c-listening-intent-native-draft";RUNNER="ci/c-listening-intent-runner-draft"
SOURCE_REF="c4457d00caa737abf75395a2509873b5dafec55c";SOURCE_TREE="fbe1b245bf57e3ad6b9fce4f860ccd1c51fa1395"
SOURCE_ANCHOR="d29614dc33e13cd942c7c51e0afd39724de86fcf"
FROZEN="3afb9076f35c41c8cd5e8ad31aeba8f75907662d";TREE="deaad3e528f01177ebca67dc6fc112299c62b7d2"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
TEMPLATE=".github/workflows/duo-cancel-decoder-preflight-d09.yml"
TEMPLATE_REF="49bc6211b649a41dc9ed384cc3e3fc84e9b712ca";TEMPLATE_PARENT="5879c5e2b86a906a3effada268d71f5e260630ec"
TEMPLATE_SHA="003683a9531c224fe50e1d6c4b6b9a985081ef499e8dc785b2f59c05fb7ad6e1"
OLD_GEN="ci/combined35-workflow-draft/build_wiring.py";OLD_GEN_SHA="834aca476fac8a3b0e88817ff9a20654391882570b7b514f485142fe4a965d41"
NEW=".github/workflows/duo-c-listening-intent-files-native.yml"
MESSAGE="Verify actual Files EPUB system listening intent with strict original receipt [duo-c-listening-intent-files-native]"
TITLE="C actual imported EPUB system listening intent and strict original receipt"
CASE="DuoReaderUITests/CListeningIntentTests/testRealFilesEPUBPauseResumeAndBothExits"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
PINS={
TEMPLATE:TEMPLATE_SHA,OLD_GEN:OLD_GEN_SHA,
SOURCE+"/CListeningIntentTests.swift":"b2ac50d895bd783fdf9c9533989ffc527edcfe55741685bf2e237b07114a9842",
SOURCE+"/IntentAudit.swift.in":"0445d15e7550baebed1f332d48a29b094ec25664cf9f14b00ae9ecf1fa7602df",
SOURCE+"/ListenTail.swift.in":"4f832dafc988c648a58ab247eb9b61082fb6753c454b4320fe182db7bd67ce63",
SOURCE+"/README.md":"ccea2981fd94ab1f92e22f9033a64c2afa60b17eb9fcbf2688bb420cca39c3fa",
SOURCE+"/host.py":"d1a50227ff00fc7d7e08f75279f7f02b856ae5933d6e0db70da7fa686aa2075a",
SOURCE+"/manifest.json":"2d0460d7c4851e1c6848c002f782b698f466e62a4fefca3efc25649896abd700",
SOURCE+"/source.py":"5f8f6fb36e6fc98db64966c671fe0be6ba7f15638a4d84ffdd43fb6e08ea9d75",
SOURCE+"/test_candidate.py":"4f1b99bfe787ff0d8769b79b3aaad868e4eb7db9531ccb03a342e995448b2512",
RUNNER+"/README.md":"60e82e439e9cebb180a83f1b7724ebea7308f5d67b821517c572092e1fe5f3cc",
RUNNER+"/native.py":"d94380db67b7bcd20093753781a85f8d0260a8d3cca653d1d5d5c7e290f7e235",
RUNNER+"/run-and-seal.sh":"e0b020a9664a23e516538f99107a794726a209cfef25fc020c888a0b6727e435",
RUNNER+"/run.sh":"7ad62e6f8eec9225ccc3b34a7c3349881a69e100c0b6f70446c41f3974ff3128",
RUNNER+"/test_native.py":"f2d9103f88b04458505f84a5841e86083c919359856bf1bce58a9bdaec603b4a",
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
    need(not git("log","--format=%H","-G",RUNNER+"/run-and-seal.sh|"+CASE,FROZEN+".."+parent,"--",".github/workflows"),"later same C listening intent case workflow history")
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
    source=load(parent,SOURCE+"/source.py","reviewed_c_intent_source")
    native=load(parent,RUNNER+"/native.py","reviewed_c_intent_native")
    need(source.CASE==native.CASE==CASE and native.FREEZE==SOURCE_REF and native.TREE==SOURCE_TREE and source.BASE==SOURCE_ANCHOR,"exact C native identity")
    need(native.CAPTURE=={"ci/record_shelf76.py":"e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02","ci/phone_decode.swift":"8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"},"exact capture/decoder source")
    m=json.loads(blob(parent,SOURCE+"/manifest.json"));need(len(m["initial"])==len(m["final"])==37 and m["case"]==CASE,"exact source/test map")
    for group in (PINS,source.PINS,native.PINS):
        for p,h in group.items():
            freeze=FROZEN if p.startswith(RUNNER+"/") else SOURCE_REF
            need((p not in pins or pins[p]==h) and sha(blob(parent,p))==h==sha(blob(freeze,p)),"transitive source input drift "+p);pins[p]=h
    need(len(pins)==151,"exact full transitive input scope")
    for r in (SOURCE_ANCHOR,SOURCE_REF,FROZEN,TEMPLATE_REF):
        git("merge-base","--is-ancestor",r,parent);values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    raw=blob(TEMPLATE_REF,TEMPLATE);need(sha(raw)==TEMPLATE_SHA,"actual prior native template")
    t=raw.decode()
    t=replace(t,"name: D09 fresh double cancellation with exact precompiled HEVC decoder on iPhone 17","name: "+TITLE)
    t=replace(t,TEMPLATE,NEW,3);t=replace(t,TEMPLATE_PARENT,parent,3)
    t=replace(t,"Verify fresh double cancellation with precompiled exact HEVC decoder [duo-cancel-decoder-preflight]",MESSAGE)
    t=replace(t,"timeout-minutes: 60","timeout-minutes: 100")
    t=t.replace("d09-transfer","c-listening-intent-transfer").replace("d09-failed","c-listening-intent-failed").replace("$RUNNER_TEMP/d09.","$RUNNER_TEMP/c-listening-intent.")
    t=replace(t,"name: d09-cancel-decoder-preflight-","name: c-listening-intent-files-")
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
        marker=f"C_INTENT_TREE_{i}"
        rows.append(f"cat > ../tree-{i} <<'{marker}'");rows.extend(tree.decode().splitlines());rows.extend([marker,f"git ls-tree -r HEAD -- {d} | cmp - ../tree-{i}",f'test -z "$(find {d} -type l -print)"'])
    rows.extend([f"python3 -I -B {SOURCE}/test_candidate.py . -q 3>&-",
                 f"python3 -B {RUNNER}/test_native.py . -q 3>&-",
                 "printf 'C_INTENT_SOURCE_RUNNER_REGRESSIONS OK\\n' >&3",
                 "phase=CANDIDATE",'git worktree add --detach ../c-listening-intent-prepare "$GITHUB_SHA" 3>&-',
                 f'(cd ../c-listening-intent-prepare && python3 -I -B {SOURCE}/source.py check --ref "$GITHUB_SHA" && python3 -I -B {SOURCE}/source.py prepare --ref "$GITHUB_SHA" && python3 -I -B {RUNNER}/native.py capture --ref "$GITHUB_SHA" && python3 -I -B {RUNNER}/native.py donor --ref "$GITHUB_SHA") > ../prepare.log 2>&1 3>&-',
                 'test "$(grep -xc \'C_LISTENING_INTENT_SOURCE_ONLY_PREPARE OK\' ../prepare.log)" = 1',
                 'test "$(grep -c \'^C_INTENT_NATIVE_CAPTURE_SOURCE \' ../prepare.log)" = 1',
                 'test "$(grep -xc \'C_INTENT_NATIVE_DONOR_SOURCE c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a\' ../prepare.log)" = 1',
                 'git worktree remove --force ../c-listening-intent-prepare 3>&-','test -z "$(git status --short --untracked-files=all)"',
                 "printf 'C_INTENT_EXACT_SOURCE_SCOPE 37_PRODUCT_OBSERVER_TEST_2_CAPTURE_1_DONOR OK\\nCANDIDATE OK\\n' >&3"])
    t=before+"".join("          "+x+"\n" for x in rows)+end+after
    # Preserve exact known toolchain, runtime and verified age archive
    # setup. The sealed wrapper owns native+original gate+stream only once.
    oldstart="          phase=NATIVE\n";oldend="      - name: Transfer one ciphertext\n"
    need(t.count(oldstart)==t.count(oldend)==1,"exact native seal boundary")
    head,tail=t.split(oldstart,1);_,steps=tail.split(oldend,1)
    body='''          phase=NATIVE_AND_SEAL
          test "$RECIPIENT" = "RECIPIENT_PIN"
          cipher="$RUNNER_TEMP/c-listening-intent-transfer/object.age"
          result=pass
          account="$(/usr/bin/id -un)"
          test -n "$account"
          env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" \\
            LANG=en_US.UTF-8 USER="$account" LOGNAME="$account" DEVELOPER_DIR="$DEVELOPER_DIR" \\
            GIT_TERMINAL_PROMPT=0 bash RUNNER_PIN/run-and-seal.sh "$GITHUB_SHA" "$GITHUB_RUN_ID" "$temp/age.tgz" "$cipher" > ../sealed.log 2>&1 3>&- || result=fail
          test -s "$cipher" && test -f "$cipher" && test ! -L "$cipher"
          digest="$(shasum -a 256 "$cipher" | cut -d' ' -f1)"
          test "$(grep -xc "C_INTENT_NATIVE_SEALED $result $digest" ../sealed.log)" = 1
          if [[ "$result" == fail ]]; then touch "$RUNNER_TEMP/c-listening-intent-failed"; fi
          printf 'C_INTENT_NATIVE_OUTCOME %s\\n' "$result" >&3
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
    print("C_INTENT_FILES_NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("C_INTENT_FILES_SCOPE_ONLY_OK")
    else:need(a.out is not None,"outside destination required");build(a.parent,a.out)
