"""Exact-parent dormant P0 signed generic precreate build-only workflow."""
import argparse
import hashlib
import re
import subprocess as sp
import sys
from pathlib import Path

DIR="ci/duo-cover-signed-workflow-draft"
FILES=("README.md","generate.py","test_generate.py")
SOURCE="ci/duo-cover-signed-receipt-draft"
FREEZE="47e6c9010b28607cfbc0658c33bac1b8da0b9458"
SOURCE_TREE="0669d58b78227b8761ba8a6608e890f80b709ecc"
BUILD="ci/duo-cover-signed-build-draft"
BUILD_FREEZE="6538b3f1a4adc8b6d724935c037aefd070afaa55"
BUILD_TREE="7039f99cd9c5883ae7ef03de5537ee83fef1b624"
ACT="79523b11180041ffaadcdb7b52a444a700226812"
ACT_PARENT="38062c60c575fba3d90fff226ecd959ee7ded669"
OLD=".github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml"
OLD_SHA="edfead0d5c03c4d7d06bc2d9f2efc7b3b894a03c66fd23153815702957f9fc8a"
OLD_MESSAGE="Compile exact selected36 F02 F03 E06 D06 V2 in fresh bounded depth1024 allocation [duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024]"
OLD_NS="combined36-f02-f03-e06-d06-selected-compile-v2-depth1024"
NEW=".github/workflows/duo-p0-signed-generic-build-depth1024-v1.yml"
MESSAGE="Compile exact P0 cover-only signed generic build before device creation [duo-p0-signed-generic-build-depth1024-v1]"
NS="p0-signed-generic-build-depth1024-v1"
MARKER="DUO_P0_SIGNED_GENERIC_BUILD_DEPTH1024_V1"
STATIC="P0 SIGNED GENERIC BUILD SOURCE ONLY OK"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
PROD=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
DEPTH=1024
RESERVE=8
REFS={
 BASE:"bee549ee1df1ceaa7c6ca7d27088e8b2815ab907",
 ACT:"f3977b8ff6d90bd003c10eab9f5b573137f721b7",
 ACT_PARENT:"ea641f7216566d356f4268e539f51e4214cb4636",
 "74d81b9aeb6c44affd3c207bdcfada54c980caf1":"536fa100f24045baf8588c9d50303c63a80fb5e3",
 "94aef0edf56481efbd7af4a327e3236b6281353f":"29ffeb892b8a27c983fc40f5fb26979500013014",
 BUILD_FREEZE:"8e73440d7ac9a5c7ab1238f35ae3313642c9ba77",
 FREEZE:"8b64b4bc60b147d002b0b46ea5b827fd836a0201",
 "daaf6c952dc3d0ddd93c492e70f5927d04800feb":"e56352235a66c18fbc782d597dfad1fd2180aa2e",
 "038812906e27324b95b3b35eeb1ffa9abcb3876a":"4389d3a4af521eb8481d42517081afa0a6b632cb",
}
PINS={
 SOURCE+"/README.md":"b13db43cfb77bbef5c7f555fe155fbd11a7d7f18e33b9130ed5a77707da29b61",
 SOURCE+"/contract.py":"a5f98aba948d43b9aa91778209f5a01e135eb2b56604f530145fa242ae35f706",
 SOURCE+"/sender.py":"26880e4bd14fb58a5b0e31ec90cca1ff4e9e5bafc3c68b2fac5160c3e64c56af",
 SOURCE+"/receipt.py":"44d4ddd51ad31cde49fee8d13fff88dbf4b74cc01de25296d238d28c91986d9f",
 SOURCE+"/test_receipt.py":"d72f490d19ef070aa6574532289fd4a87b61eb25cb28a194d94dda10266490b9",
 BUILD+"/README.md":"b55389e6b5270a2026b453c2398493327cbd3da377265494ca5299e18e7bde32",
 BUILD+"/scope.py":"c66be253d649345ae04a0ca5826d2172c00ac7f066b08f473a4c593ec8032ec6",
 BUILD+"/build.py":"d33c4229117016847bf179125a92c023a6b6237e08c689a15880693b3cdba7a9",
 BUILD+"/test_build.py":"96ccec2b59c2349aa8dda5b627dc9298b0d95a5d7d1b121df0a7fca1bff5fd1d",
 "ci/duo-cover-decoder-owned-draft/owned.py":"285b9d6bb77c27f95bb8534f1c904a5a0a216a7ed0629d2ae5b03b412dec6b36",
 "ci/duo-cover-only-budget-draft/check.py":"0fddf3195f751d3ae534e4e901fc05830f7fa962cf29c1693ba9ba9a994c6789",
 "ci/folded-margin-cover-seam-draft/replay.py":"1482be8bf561d86f667d1fec8053ceb310acf7c3619a316f5cdaaf6a7f2bb1e3",
 "ci/f02-f03-minimal-app-compile-v2-draft/scope.py":"45e4cff3ffc1910035430fa915436092059aa1de1117aab963483328ccee6a0a",
 "ci/archive-live-generated-v5-draft/generated.py":"4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802",
 "ci/strict-swift-filelist-draft/filelist.py":"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d",
 "ci/modular-compile-final-audit-draft/audit.py":"17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927",
 "ci/modular-compile-gate-draft/gate.py":"032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4",
 "ci/combined39-b-early-receiver-draft/verify.py":"d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b",
 "ci/archive-live-generated-v5-draft/cipher_sha.py":"bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c",
 OLD:OLD_SHA,
}

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120,stderr=sp.DEVNULL)
def row(repo,ref,p):return git(repo,"ls-tree",ref,"--",p).decode().strip()
def blob(repo,ref,p):
    need(re.fullmatch(r"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p),row(repo,ref,p)),"exact regular source "+p)
    return git(repo,"show",ref+":"+p)
def once(t,a,b,n=1):
    need(t.count(a)==n,"exact template anchor");return t.replace(a,b)

def source(repo,parent):
    repo=Path(repo).resolve()
    need(re.fullmatch("[a-f0-9]{40}",parent) and git(repo,"rev-parse",parent+"^{commit}").decode().strip()==parent,"exact parent")
    need(not row(repo,parent,NEW) and not git(repo,"log","--format=%H",ACT+".."+parent,"--",OLD,NEW),"old actual transport and unique new route")
    need(git(repo,"show","-s","--format=%P",ACT).decode().strip()==ACT_PARENT and git(repo,"show","-s","--format=%B",ACT).decode().rstrip("\n")==OLD_MESSAGE and git(repo,"diff","--no-renames","--name-status",ACT_PARENT,ACT,"--").decode().strip()=="A\t"+OLD,"exact actual successful transport activation")
    need(not git(repo,"diff","--name-status",BASE,parent,"--",*PROD),"unchanged formal product scope")
    raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),"exact historical template")
    for folder,ref,tree in ((SOURCE,FREEZE,SOURCE_TREE),(BUILD,BUILD_FREEZE,BUILD_TREE)):
        need(row(repo,parent,folder)==row(repo,ref,folder)=="040000 tree "+tree+"\t"+folder,"exact source package tree")
    pins=dict(PINS)
    for p,h in PINS.items():
        ref=ACT if p==OLD else FREEZE if p.startswith(SOURCE+"/") else BUILD_FREEZE if p.startswith(BUILD+"/") else FREEZE
        need(sha(blob(repo,ref,p))==sha(blob(repo,parent,p))==h,"exact pinned source "+p)
    own=git(repo,"ls-tree","-r","--name-only",parent,"--",DIR).decode().splitlines()
    need(set(own)=={DIR+"/"+n for n in FILES},"exact outer candidate inventory")
    for p in own:
        need(p not in pins,"unique outer input")
        pins[p]=sha(blob(repo,parent,p))
    need(blob(repo,parent,DIR+"/generate.py")==Path(__file__).read_bytes(),"exact committed generator")
    chain=git(repo,"rev-list","--first-parent","--max-count="+str(DEPTH-1),parent).decode().splitlines()
    counts={}
    for ref,tree in REFS.items():
        need(ref in chain and git(repo,"rev-parse",ref+"^{tree}").decode().strip()==tree,"exact history/tree closure")
        git(repo,"merge-base","--is-ancestor",ref,parent)
        n=chain.index(ref)+1
        need(int(git(repo,"rev-list","--count",ref+".."+parent))+1==n,"actual total/first-parent count")
        counts[ref]=n
    need(max(counts.values())+RESERVE<DEPTH and len(chain)>max(counts.values())+RESERVE,"bounded shallow depth reserve")
    return raw.decode(),pins,counts,git(repo,"rev-parse",parent+":ci").decode().strip(),git(repo,"rev-parse",ACT+":ci").decode().strip(),parent

def transform(template,pins,counts,ci,oldci,parent):
    start=template.index("          git cat-file -e ")
    transport=template[template.index("      - name: Transfer only selected36 compile ciphertext"):]
    head=template[:start]
    head=once(head,OLD,NEW,3)
    head=once(head,OLD_MESSAGE,MESSAGE,2)
    head=once(head,ACT_PARENT,parent,2)
    head=once(head,OLD_NS,NS,2)
    head=once(head,"name: Selected36 F02 F03 E06 D06 compile-only V2 bounded depth1024 fresh allocation","name: P0 cover-only signed generic build before device creation")
    head=once(head,"timeout-minutes: 60","timeout-minutes: 75")
    head=once(head,"Exact selected36 V2 bounded1024 and private diagnostic","Exact P0 signed build and private compile receipt")
    head=once(head,f'test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'test "$(git rev-parse HEAD:ci)" = "{ci}"')
    # One same-job monotonic origin before source fetch/regressions/age setup.
    head=once(head,"          runner_temp=",'''          origin="$(python3 -I -B -c 'import time; print(time.monotonic())')"
          runner_temp=''')
    # No alternate shallow history or branch; no native operation until all static guards pass.
    guard='          test "$(git rev-parse --is-shallow-repository)" = true\n'
    guard+='          test "$(git rev-list --first-parent --count HEAD)" = 1024\n'
    for ref,n in counts.items():
        guard+=f'          git cat-file -e {ref}^{{commit}}\n          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{n}"\n          test "$(git rev-parse --verify HEAD~{n})" = "{ref}"\n          test "$(git rev-parse {ref}^{{tree}})" = "{REFS[ref]}"\n'
    guard+=f'          test "$(git rev-parse HEAD:{SOURCE})" = "{SOURCE_TREE}"\n          test "$(git rev-parse HEAD:{BUILD})" = "{BUILD_TREE}"\n'
    guard+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+"          END\n          shasum -a 256 -c ../inputs\n"
    body="""          phase=SOURCE_STATIC
          mkdir -m 700 "$temp/regression-tmp"
          export TMPDIR="$(cd "$temp/regression-tmp" && pwd -P)"
          python3 -B ci/duo-cover-signed-build-draft/test_build.py "$PWD" -q 3>&-
          python3 -B ci/duo-cover-signed-receipt-draft/test_receipt.py "$PWD" -q 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'P0 SIGNED GENERIC BUILD SOURCE ONLY OK\\n' >&3
          phase=ENCRYPTOR
          curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
          echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
          tar -C .. -xzf ../age.tgz age/age
          test "$(../age/age --version)" = v1.3.1
          phase=APP_COMPILE
          mkdir -m 700 "$temp/scratch"
          rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \\
            python3 -I -B ci/duo-cover-signed-receipt-draft/sender.py run --repo "$PWD" --scratch "$temp/scratch" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" --origin "$origin" 3>&- || rc=$?
          status=blocked
          if [[ "$rc" = 0 ]]; then status=complete; fi
          [[ "$rc" = 0 || "$rc" = 1 ]]
          [[ -f "$temp/scratch/report.json" && ! -L "$temp/scratch/report.json" ]]
          phase=SEAL
          cipher_sha="$(python3 -I -B ci/duo-cover-signed-receipt-draft/sender.py seal --repo "$PWD" --scratch "$temp/scratch" --transfer "$transfer" --age "$temp/age/age" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" --status "$status" --origin "$origin" 3>&-)"
          [[ "$cipher_sha" =~ ^[a-f0-9]{64}$ ]]
          [[ -f "$transfer/diagnostics.age" && ! -L "$transfer/diagnostics.age" ]]
          test "$(wc -c < "$transfer/diagnostics.age" | tr -d ' ')" -le 13631488
          test "$(find "$transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
          test "$cipher_sha" = "$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$transfer/diagnostics.age" 3>&-)"
          printf 'DUO_P0_SIGNED_GENERIC_BUILD_DEPTH1024_V1 %s %s\\n' "$status" "$cipher_sha" >&3
          if [[ "$status" = blocked ]]; then touch "$runner_temp/p0-signed-generic-build-depth1024-v1-failed-$GITHUB_RUN_ID"; fi
"""
    transport=transport.replace(OLD_NS,NS)
    transport=once(transport,"Transfer only selected36 compile ciphertext","Transfer only P0 signed build ciphertext")
    transport=once(transport,"Remove only this selected36 compile transfer","Remove only this P0 signed build transfer")
    text=head+guard+body+transport
    need(text.count("actions/upload-artifact@")==1 and text.count("sender.py run")==text.count("sender.py seal")==1
         and "--depth=1024" in text and "timeout-minutes: 75" in text and "  group: duo-d09-root-273\n" in text
         and "runs-on: xcode-27" in text and "cancel-in-progress: false" in text and "workflow_dispatch" not in text
         and "simctl" not in body and "test-without-building" not in body and "RECIPIENT: age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg" in text,"exact one private compile-only transport")
    return text
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
    need(re.fullmatch("[a-f0-9]{40}",head) and git(repo,"show","-s","--format=%P",head).decode().strip()==parent and git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact activation child")
    need(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW and row(repo,head,NEW).startswith("100644 blob ") and blob(repo,head,NEW)==render(repo,parent).encode(),"exact workflow-only child")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--parent",required=True);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print("P0 SIGNED BUILD OUTER SOURCE ONLY OK")
    else:sys.stdout.write(render(a.repo,a.parent))
