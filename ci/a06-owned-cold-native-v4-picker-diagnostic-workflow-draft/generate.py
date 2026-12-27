"""Distinct A06 V4 passive picker lifecycle diagnostic workflow; dormant, no activation."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/a06-owned-cold-native-v4-picker-diagnostic-draft"
OLD="ci/a06-owned-cold-native-v4-draft"
PRECISION="ci/a06-precision-step-draft"
FAILED="fb6a140b7594d174ec3cb3e9e06ef728061c34ab"
FAILED_TREE="1bd5a6c6b46211920d628d78a0cb5e7cfd95100f"
FAILED_PARENT="a18cac8809b61b90e68518f2f9fec70772ec5e13"
TEMPLATE=".github/workflows/duo-a06-owned-real-files-cold-v4.yml"
TEMPLATE_SHA="717e10a3824fbd84bb0e33570e7c82001e96f8cecfffa80b5dad6907a06e1f1d"
FAILED_MESSAGE="Verify actual A06 owned TXT appearance and one-percent precision steps cold persistence V4 [duo-a06-owned-real-files-cold-v4]"
FREEZE="22194f13e0ae663038de2a26b8a83c854fa5669c";TREE="a63ac94d9cb39bf6929f0a31f7f056221bb72a6a"
V4_FREEZE="7db59178f6ee96f2ef3ad4aa970a75d671dcc18e";V4_TREE="c84b3d69ca3acaec09e7c2f5ea93b786f988baef"
PRECISION_FREEZE="b086349f3e96e3dce4c37b755276005bcc203709";PRECISION_TREE="57f4bf4343c9619867e2bb10cc1c93218286a6dd"
NEW=".github/workflows/duo-a06-owned-real-files-cold-v4-picker-diagnostic.yml"
MESSAGE="Verify actual A06 V4 passive picker lifecycle diagnostic and unchanged precision cold gates [duo-a06-owned-real-files-cold-v4-picker-diagnostic]"
MARKER="A06_REAL_FILES_COLD_APPEARANCE_V4_PICKER_DIAGNOSTIC_PASS"
FAIL_LEDGER="A06 PICKER FAILURE DIAGNOSTICS "
HOST="A06_PAPER_BRIGHTNESS_PRECISION_HOST_OK"
HOST_SOURCE="A06_PRECISION_HOST_SOURCE 3b469806dab648e5838fd005f1215c12eadeb3413038274de14fd315b61950be"
TRACE="A06 PRECISION STEP GATE OK "
DEPTH=512
PINS={TEMPLATE:TEMPLATE_SHA,**{DIR+"/"+n:h for n,h in {'README.md': '5d83af1efb12713c1fba5b320c2761df7fbfe040525e6b8075ae32f0a3694ee3', 'diag.py': 'c8c71a7ace16a261420da7c08edb1804d4baaa3f55d6e9dde55445f3cac1643b', 'failure_ledger.py': '41e3b362dd0a484ac8184e16644466e6c95fafb2c972725609d2f65f4a79e998', 'picker-diagnostic.patch': '90eae34d65e23498be7b82c255e10049ccdc5c0301d52dcaf094110528b5fdac', 'run.sh': '85bf3e1aef0cd97ebc07a9c51342793a28a5312bccb59efe2a04f033c8cb1809', 'source_diag.py': 'ceb418c8b23b46e1f87f0833854e331dfd765851df67665642a92bdcdcb632b7', 'test_diag.py': '8fa7409ca9f36b57e3b5dc55442975bdbe9c1865c620d1a892e8d148ddca1e50'}.items()}}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def blob(ref,p):
    row=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def once(t,a,b,count=1):
    need(t.count(a)==count,"exact failed template drift "+a[:70]);return t.replace(a,b)
def splitblock(t,start,end):
    need(t.count(start)==t.count(end)==1,"exact template block");a=t.index(start)+len(start);b=t.index(end,a)
    return t[:a],t[a:b],t[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW),"new diagnostic workflow already exists")
    for ref,tree in ((FAILED,FAILED_TREE),(FREEZE,TREE),(PRECISION_FREEZE,PRECISION_TREE),(V4_FREEZE,V4_TREE)):
        need(git("rev-parse",ref+"^{tree}").decode().strip()==tree,"exact frozen tree")
        git("merge-base","--is-ancestor",ref,parent)
    need(not git("log","--format=%H","-G","a06-owned-cold-native-v4-picker-diagnostic-draft/run.py|duo-a06-owned-real-files-cold-v4-picker-diagnostic",FREEZE+".."+parent,"--",".github/workflows"),"diagnostic activation already in history")
    need(not git("diff","--name-only","1cede001a6f0767e31b81f4980e47b206ff31c60",parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal scope drift")
    raw=blob(FAILED,TEMPLATE);need(sha(raw)==TEMPLATE_SHA,"exact actual terminal-failed V4 template")
    t=raw.decode()
    a,body,b=splitblock(t,"          cat > ../inputs <<'INPUTS'","          INPUTS\n")
    pins={};rows=body.strip("\n").splitlines();need(len(rows)==138,"exact old V4 138 pin lines")
    for line in rows:
        m=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line)
        need(m is not None,"old V4 pin syntax")
        h,p=m.groups();need(p not in pins and sha(blob(FAILED,p))==sha(blob(parent,p))==h,"former V4 input drift "+p);pins[p]=h
    for p,h in PINS.items():
        frozen=FAILED if p==TEMPLATE else FREEZE
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(frozen,p))==h,"diagnostic exact new input "+p);pins[p]=h
    need(len(pins)==146,"exact diagnostic transitive input count")
    for d,ref in ((DIR,FREEZE),(OLD,V4_FREEZE),(PRECISION,PRECISION_FREEZE)):
        need(git("ls-tree","-r",ref,"--",d)==git("ls-tree","-r",parent,"--",d),"exact preserved or new package tree "+d)
    t=a+"\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items()))+b
    a,body,b=splitblock(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY")
    lines=body.strip("\n").splitlines();need(len(lines)%3==0 and len(lines)>=3,"old V4 ancestor block")
    values={}
    for i in range(0,len(lines),3):
        m=re.fullmatch(r"          git cat-file -e ([0-9a-f]{40})\^\{commit\}",lines[i]);need(m is not None,"old ancestor syntax")
        r=m[1];need(r not in values and lines[i+1]==f"          git merge-base --is-ancestor {r} HEAD","old exact ancestry syntax")
        k=re.fullmatch(r'          test "\$\(git rev-list --count '+r+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2])
        need(k is not None and int(k[1])==int(git("rev-list","--count",r+".."+FAILED)),"actual V4 parent count")
        values[r]=int(git("rev-list","--count",r+".."+parent));git("merge-base","--is-ancestor",r,parent)
    for r in (FAILED,FREEZE,PRECISION_FREEZE,V4_FREEZE):values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=DEPTH,"bounded depth512 insufficient")
    t=a+"\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())+b
    # Prior actual failed workflow path remains itself a pin. Replace only
    # activation references outside the immutable pin block.
    a,body,b=splitblock(t,"          cat > ../inputs <<'INPUTS'","          INPUTS\n")
    need(a.count(TEMPLATE)+b.count(TEMPLATE)==4,"exact previous activation path references")
    t=a.replace(TEMPLATE,NEW)+body+b.replace(TEMPLATE,NEW)
    t=once(t,FAILED_MESSAGE,MESSAGE)
    t=once(t,"name: A06 actual owned TXT appearance and one-percent precision cold persistence V4","name: A06 V4 passive picker lifecycle diagnostic with unchanged precision cold gates")
    t=once(t,f"github.event.before == '{FAILED_PARENT}'",f"github.event.before == '{parent}'")
    t=once(t,"          base="+FAILED_PARENT,"          base="+parent)
    t=once(t,f'          test "$(git show -s --format=%P HEAD)" = "{FAILED_PARENT}"',f'          test "$(git show -s --format=%P HEAD)" = "{parent}"')
    need(t.count(f"--depth={DEPTH}")==1,"exact bounded512 template")
    anchor="          shasum -a 256 -c ../inputs\n"
    extra=""
    for d,ref,tree in ((DIR,FREEZE,TREE),):
        extra+=f'          test "$(git rev-parse {ref}^{{tree}})" = "{tree}"\n          git ls-tree -r HEAD -- {d} | cmp - <(git ls-tree -r {ref} -- {d})\n          test -z "$(find {d} -type l -print)"\n'
    extra+=f'          test "$(git rev-parse {FAILED}^{{tree}})" = "{FAILED_TREE}"\n'
    t=once(t,anchor,anchor+extra)
    # Fixed six source/metadata/negative tests only; sibling test imports
    # require -B, not -I. No Swift/native/age before toolchain.
    start=f'          python3 -I -B {OLD}/test_v4.py . Tests.test_exact_reconstruct_and_strict_generated_filelist Tests.test_full_precision_manifest_and_strict_old_gates Tests.test_every_exact_bound_and_tap_negatives Tests.test_exact_fixture_and_runner_delta -q 3>&-\n'
    t=once(t,start,f'          python3 -B {DIR}/test_diag.py . -q 3>&-\n')
    t=once(t,"A06_V4_SOURCE_REGRESSIONS OK","A06_V4_PICKER_DIAGNOSTIC_SOURCE_REGRESSIONS OK")
    t=once(t,f"{OLD}/source_v4.py prepare --ref",f"{DIR}/source_diag.py prepare --ref")
    t=once(t,"A06_SOURCE_PREPARED a06-owned-real-files-cold-v4 bb7c311ec3802db2247591185076cfa48eea06b11109b75404d06b281e9c7f10",
              "A06_SOURCE_PREPARED a06-owned-real-files-cold-v4-picker-diagnostic bb7c311ec3802db2247591185076cfa48eea06b11109b75404d06b281e9c7f10")
    t=once(t,f'{OLD}/run.sh "$GITHUB_SHA"',f'{DIR}/run.sh "$GITHUB_SHA"')
    t=once(t,"A06_REAL_FILES_COLD_APPEARANCE_V4_PASS",MARKER)
    # Defensive outer veto: no failure-only ledger ever permits a positive seal.
    anchor=f"              test \"$(grep -xc '{MARKER}' citation-proof/run.log)\" = 1 || result=fail\n"
    t=once(t,anchor,anchor+f"              test \"$(grep -c '^{FAIL_LEDGER}' citation-proof/run.log)\" = 0 || result=fail\n")
    t=t.replace("a06-cold-v4-transfer","a06-cold-v4-picker-diagnostic-transfer").replace("a06-cold-v4-failed","a06-cold-v4-picker-diagnostic-failed").replace("$RUNNER_TEMP/a06-cold-v4.","$RUNNER_TEMP/a06-cold-v4-picker-diagnostic.")
    t=once(t,"name: a06-owned-cold-v4-","name: a06-owned-cold-v4-picker-diagnostic-")
    t=once(t,"      - name: Transfer one ciphertext\n        uses:","      - name: Transfer one ciphertext\n        id: transfer_ciphertext\n        if: ${{ success() && !cancelled() }}\n        timeout-minutes: 3\n        uses:")
    t=once(t,'      - name: Preserve the native outcome\n        shell: bash\n        run: test ! -e "$RUNNER_TEMP/a06-cold-v4-picker-diagnostic-failed"','''      - name: Preserve native and actual transfer outcome
        if: ${{ !cancelled() }}
        timeout-minutes: 1
        env:
          TRANSFER_OUTCOME: ${{ steps.transfer_ciphertext.outcome }}
          TRANSFER_ID: ${{ steps.transfer_ciphertext.outputs['artifact-id'] }}
          TRANSFER_DIGEST: ${{ steps.transfer_ciphertext.outputs['artifact-digest'] }}
        shell: bash
        run: |
          set +x
          set -euo pipefail
          umask 077
          exec >/dev/null 2>&1
          test "$TRANSFER_OUTCOME" = success
          [[ "$TRANSFER_ID" =~ ^[1-9][0-9]*$ ]]
          [[ "$TRANSFER_DIGEST" =~ ^[a-f0-9]{64}$ ]]
          test ! -e "$RUNNER_TEMP/a06-cold-v4-picker-diagnostic-failed"''')
    need(t.count("bash "+DIR+"/run.sh")==1 and t.count("python3 -I -B ci/d09/seal.py")==1 and "test_pure_actual_feedback_swift" not in t and "test_v4.py . Tests." not in t and "workflow_dispatch" not in t and "secrets." not in t and t.count(FAIL_LEDGER)==1,"native diagnostic only")
    return t,pins,values
def verify(parent,head):
    t,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent,"exact direct parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child scope")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==t.encode(),"exact child mode/bytes")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(t)
    print("A06 V4 PICKER DIAGNOSTIC NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("A06_V4_PICKER_DIAGNOSTIC_WORKFLOW_SCOPE_ONLY_OK")
    else:need(a.out is not None,"outside output required");build(a.parent,a.out)
