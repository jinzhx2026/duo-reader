"""One exact-parent semantic PDF dual AX and separately bound precompiled HEVC activation.
Outputs only a newly named workflow, never the worktree. No push or dispatch.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

OLD=".github/workflows/duo-pdf-dual-return-ax-fresh-d09.yml"
NEW=".github/workflows/duo-pdf-dual-picker-preflight-d09.yml"
OLD_SHA="b0a5d742eccd7335fbc3bcfbd167ff1c8ecd2900fc0ed9903f7fc9e531975cc9"
OLD_ACT="945cface301e9b914cdb97b4046dcb2f81cebf3d"
FIRST_AX="e36aff9ecc2e570d6f7c19b0a8983f203d75b7f3"
OLD_PARENT="cbbf25093832c03e773fa1373213d14a308a8350"
OLD_MESSAGE="Observe actual dual PDF return AX after unassigned activation [duo-pdf-dual-ax-fresh]"
MESSAGE="Verify real dual PDF semantic picker with passive AX and precompiled HEVC [duo-pdf-dual-picker-preflight]"
COMBINED="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
PRODUCT="1cede001a6f0767e31b81f4980e47b206ff31c60"
CANDIDATE="c8a76b1707ebcdedc4a5dbaa999b3d463a9b4d9b"
CANDIDATE_COMMIT_TREE="dec7929fc427c590e953a03159a2a01c93449191"
BASELINES=(COMBINED,PRODUCT,FIRST_AX,OLD_ACT,CANDIDATE)
PRODUCT_PATHS=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
PRE_DIR="ci/pdf-dual-picker-draft"
HELPER_DIR="ci/cancel-decoder-preflight-draft"
SAVE="ci/share-persistence-draft/save_root.swift.txt"
TREES={
    PRE_DIR:"9d63244dc0b02d20cf57b70ee54933d5b287bf24",
    HELPER_DIR:"a4302cd1996e3a2383f3882c2b88c0d7544a8ac9",
}
ADDED={
    PRE_DIR+"/README.md":"8ffcb52ee7b0d6f7d513523bde0e0286b72ade5453f123c80d8d7483ded06e51",
    PRE_DIR+"/root_ready.py":"21d64d628ce2ad4b530926bf834949c0c717cd4fee8ec820b1d649f4bdead877",
    PRE_DIR+"/test_root_ready.py":"5bd566663ead2ba2b1a7bf5eb4aab13b61d53de788efecc19dc13d33a3cfe9c3",
    HELPER_DIR+"/README.md":"d576b98e3f422136705e9bd9741ed878969d10b71cfe18e18038edb66053d838",
    HELPER_DIR+"/decoder.py":"26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710",
    HELPER_DIR+"/run.sh":"6737ed3eec1c104434161303ab8421117ebcb975af55f394128b808aaa2e8b74",
    HELPER_DIR+"/test_decoder.py":"fc134f4d622bc4ef718a01ba04f0b1974571cb3cffc50c1119b301ab3b6d843d",
    SAVE:"02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0",
    OLD:OLD_SHA,
}
SUPPORT=("ci/d09","ci/pdf-d09","ci/pdf-dual-d09","ci/epub-d09","ci/epub-return-controls",
         "ci/format-candidates","ci/pdf-sdk273","ci/start-ab")
SHARED="ci/pdf-dual-d09/run.sh"
TEST="ci/pdf-dual-d09/PDFDualRootTests.swift"
OBSERVER="ci/pdf-dual-d09/observe_return.py"
SHARED_SHA="2dcbf0d06e6ce2fd1d11e35e607748f728ccfded4a5a25367033d42b70ad3add"
TEST_SHA="97c8c11e9c8cc817938dd3921778eac5626c84d0ea8d5d28ababcad7aa5bf77c"
OBSERVER_SHA="a165f1d0b7a49fb422aefe29c16f3d5b4bb7181b00a36eb6a689779decdbb13e"
CASE="DuoReaderUITests/PDFDualRootTests/testTwoBooksRemainIndependent"

def git(*args): return subprocess.check_output(["git",*args])
def blob(ref,path): return git("show",ref+":"+path)
def digest(raw): return hashlib.sha256(raw).hexdigest()
def exactly(s,a,b,n=1):
    if s.count(a)!=n: raise RuntimeError("reviewed template drift: "+repr(a[:90]))
    return s.replace(a,b)
def regular(ref,path):
    row=git("ls-tree",ref,"--",path).decode().splitlines()
    if len(row)!=1 or not re.fullmatch(r"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path),row[0]):
        raise RuntimeError("not a regular pinned blob: "+path)
    return blob(ref,path)
def tree(ref,path):
    return git("rev-parse",ref+":"+path).decode().strip()

def ancestry(parent):
    if git("rev-parse","--is-shallow-repository").strip()!=b"false":
        raise RuntimeError("full local history required")
    values={}
    for ref in BASELINES:
        git("cat-file","-e",ref+"^{commit}")
        git("merge-base","--is-ancestor",ref,parent)
        values[ref]=int(git("rev-list","--count",ref+".."+parent))
    return values
def choose_depth(values):
    if set(values)!=set(BASELINES) or any(type(n) is not int or n<0 for n in values.values()):
        raise RuntimeError("invalid baseline distances")
    for n in (128,256):
        if max(values.values())+2<=n:return n
    raise RuntimeError("required ancestry exceeds bounded fetch")

def pins(wf):
    match=re.search(r"(?m)^          cat > ../inputs <<'END'\n(.*?)^          END$",wf,re.S|re.M)
    if not match: raise RuntimeError("missing historical ledger")
    rows={}
    for line in match.group(1).splitlines():
        m=re.fullmatch(r"          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)",line)
        if not m or m[2] in rows:raise RuntimeError("malformed ledger")
        rows[m[2]]=m[1]
    return rows

OLD_NATIVE='''            GIT_TERMINAL_PROMPT=0 bash ci/pdf-dual-d09/run.sh --hevc-return-ax 3>&- || result=fail
          if [[ "$result" == pass ]]; then
            python3 -I -B ci/d09_original_gate.py --case '''+CASE+''' >> citation-proof/run.log 2>&1 3>&- || result=fail
          fi
'''
NEW_NATIVE=r'''            GIT_TERMINAL_PROMPT=0 python3 -I -B ci/pdf-dual-picker-draft/root_ready.py run-disposable --precompiled 3>&- || result=fail
          if [[ "$result" == pass ]]; then
            # The exact wrapper owns one strict original gate and real binary
            # binding; independently require the ordered semantic/AX evidence
            # and its exact successful markers, without re-running the gate.
            python3 -I -B - 3>&- <<'PY_PDF_PICKER_PROOF' || result=fail
          import hashlib, json, re, sys
          from pathlib import Path
          sys.path.insert(0, "ci/d09")
          import d09
          out=Path("citation-proof")
          log=d09.evidence_file(out/"run.log",8<<20).decode(errors="replace")
          toolchain=d09.evidence_file(out/"toolchain.txt",1024)
          d09.require(toolchain.decode().splitlines()==["Xcode 27.3","Build version 27C47","27.3"],"wrong bound decoder toolchain")
          def unique(pattern):
              rows=list(re.finditer(pattern,log,re.M))
              d09.require(len(rows)==1,"missing/duplicate exact PDF picker proof marker")
              return rows[0]
          identity=unique(r"^D09 PDF_PICKER_READY pdf-dual-semantic-picker-ax-v1 da9fbe953f7fbcb95e0ccf7ebf0800014441c7df5b0e41a531b77e6332c56aca$")
          begin=unique(r"^D09 DECODER_PREFLIGHT_BEGIN$")
          compiled=unique(r"^D09 DECODER_PREFLIGHT_OK (\{[^\n]+\})$")
          executed=unique(r"^D09 PREFLIGHT_DECODER_EXECUTED (\{[^\n]+\})$")
          binding=json.loads(compiled.group(1),object_pairs_hook=d09.unique_pairs)
          endbinding=json.loads(executed.group(1),object_pairs_hook=d09.unique_pairs)
          d09.require(set(binding)=={"source_sha256","toolchain_sha256","binary_sha256"} and binding==endbinding and
              binding["source_sha256"]=="8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5" and
              binding["toolchain_sha256"]==hashlib.sha256(toolchain).hexdigest() and
              isinstance(binding["binary_sha256"],str) and re.fullmatch(r"[0-9a-f]{64}",binding["binary_sha256"]),
              "PDF decoder source/toolchain/binary binding mismatch")
          wanted=[]
          for name in ("HarborMixed","Harbor-text"):
              wanted += ["export-"+name,"save-root","save-"+name,"dual-export-"+name]
          for name in ("HarborMixed","Harbor-text"):
              wanted += ["pick-"+name+"-root","pick-"+name+"-select","pick-"+name+"-returned","dual-import-"+name]
          for label in ("a","b","a-original","b-reopen"):
              wanted += ["dual-reader-gone-"+label,"AX_PDF begin return-"+label,"AX_PDF end return-"+label,
                         "dual-shelf-ready-"+label,"dual-inventory-ready-"+label]
          wanted += ["dual-a-reopened-original"]
          ordered=list(re.finditer(r"^D09 ("+"|".join(re.escape(x) for x in dict.fromkeys(wanted))+r") [0-9]+(?:\.[0-9]+)?(?: [^\n]*)?$",log,re.M))
          d09.require([row.group(1) for row in ordered]==wanted,"actual PDF root/selection/AX snapshot order mismatch")
          app_begin=unique(r"^D09 AX_PDF_APP_BEGIN ([0-9]+)$")
          app_end=unique(r"^D09 AX_PDF_APP_END$")
          app_rows=re.findall(r"^D09 AX_PDF_APP [^\n]+$",log[app_begin.end():app_end.start()],re.M)
          d09.require(len(app_rows)==int(app_begin.group(1)) and 0<len(app_rows)<=192,"passive app observation bound/count mismatch")
          verified=unique(r"^D09 PDF SEMANTIC PICKER AND AX RETURN SEQUENCE OK$")
          original=unique(r"^D09 ORIGINAL SAMPLE GATE OK (\{[^\n]+\})$")
          receipt=json.loads(original.group(1),object_pairs_hook=d09.unique_pairs)
          d09.require(isinstance(receipt,dict) and set(receipt)=={"mode","originals"} and receipt["mode"]=="pre-seal" and
              isinstance(receipt["originals"],dict) and set(receipt["originals"])=={"01-export","02-import"},
              "wrong strict PDF original ledger outcome")
          for item in receipt["originals"].values():
              d09.require(isinstance(item,dict) and set(item)=={"count","timescale","codec"} and
                  type(item["count"]) is int and item["count"]>1 and type(item["timescale"]) is int and
                  item["timescale"]>0 and item["codec"] in ("hvc1","hev1"),"malformed strict original sample ledger summary")
          d09.require(identity.start()<begin.start()<compiled.start()<ordered[0].start()<ordered[-1].start()<
              app_begin.start()<app_end.start()<executed.start()<verified.start()<original.start(),
              "PDF native/preflight/strict evidence chronology mismatch")
          PY_PDF_PICKER_PROOF
          fi
'''

def build(parent,out):
    if not re.fullmatch(r"[a-f0-9]{40}",parent) or git("rev-parse",parent).decode().strip()!=parent:
        raise RuntimeError("exact full parent required")
    values=ancestry(parent); depth=choose_depth(values)
    if git("ls-tree",parent,"--",NEW):raise RuntimeError("activation already exists")
    if git("show","-s","--format=%T",CANDIDATE).decode().strip()!=CANDIDATE_COMMIT_TREE:
        raise RuntimeError("candidate commit tree drift")
    template=regular(parent,OLD)
    if digest(template)!=OLD_SHA or template!=regular(OLD_ACT,OLD):
        raise RuntimeError("historical fresh activation drift")
    if git("diff","--name-only",PRODUCT,parent,"--",*PRODUCT_PATHS):
        raise RuntimeError("formal product drift")
    if git("diff","--name-only",OLD_ACT,parent,"--",*SUPPORT):
        raise RuntimeError("historical support tree drift")
    for path,want in TREES.items():
        if tree(parent,path)!=want:raise RuntimeError("candidate/helper tree drift: "+path)
    old=pins(template.decode())
    if len(old)!=71 or old.get(SHARED)!=SHARED_SHA or old.get(TEST)!=TEST_SHA or old.get(OBSERVER)!=OBSERVER_SHA or set(old)&set(ADDED):
        raise RuntimeError("historical runner/test/ledger drift")
    inputs=dict(old,**ADDED)
    for path,want in inputs.items():
        if digest(regular(parent,path))!=want:raise RuntimeError("pinned input drift: "+path)
    wf=exactly(template.decode(),"name: D09 fresh dual PDF return AX diagnostic on iPhone 17",
               "name: D09 actual semantic dual PDF picker, passive AX and precompiled HEVC on iPhone 17")
    # Old path is used only in trigger and exact scope, not the old ledger.
    wf=exactly(wf,OLD,NEW,3)
    wf=exactly(wf,OLD_PARENT,parent,3)
    wf=exactly(wf,OLD_MESSAGE,MESSAGE)
    wf=exactly(wf,"--depth=128 ",f"--depth={depth} ")
    start=wf.index("          # BEGIN PINNED BASELINE ANCESTRY")
    end=wf.index("          # END PINNED BASELINE ANCESTRY",start)
    block=["          # BEGIN PINNED BASELINE ANCESTRY"]
    for ref,count in values.items():
        block.extend([f"          git cat-file -e {ref}^{{commit}}",
                      f"          git merge-base --is-ancestor {ref} HEAD",
                      f'          test "$(git rev-list --count {ref}..HEAD)" = "{count+1}"'])
    wf=wf[:start]+"\n".join(block)+"\n"+wf[end:]
    additions="".join(f"          {h}  {p}\n" for p,h in sorted(ADDED.items()))
    wf=exactly(wf,"          END\n          printf",additions+"          END\n          printf")
    # Preserve exact formal product tree identities and two dormant support
    # tree identities, independently of all per-file hash checks.
    trees=TREES
    checks="".join(f'          test "$(git rev-parse HEAD:{p})" = "{h}"\n' for p,h in trees.items())
    wf=exactly(wf,"          shasum -a 256 -c ../inputs\n",checks+"          shasum -a 256 -c ../inputs\n")
    wf=exactly(wf,"ci/pdf-sdk273 -type l -print)",f"ci/pdf-sdk273 {PRE_DIR} {HELPER_DIR} {SAVE} -type l -print)")
    wf=exactly(wf,"          printf 'PDF_DUAL_AX_REGRESSIONS OK\\n' >&3",
       f"          python3 -I -B -m unittest discover -s {HELPER_DIR} -v 3>&-\n"
       f"          python3 -I -B -m unittest discover -s {PRE_DIR} -v 3>&-\n"
       "          printf 'PDF_DUAL_PICKER_PREFLIGHT_REGRESSIONS OK\\n' >&3")
    wf=exactly(wf,OLD_NATIVE,NEW_NATIVE)
    if wf.count("github.run_attempt == '1'")!=1 or OLD_MESSAGE in wf or f"paths: [{NEW}]" not in wf:
        raise RuntimeError("fresh event fence drift")
    if "bash ci/pdf-dual-d09/run.sh" in wf or "ci/d09_original_gate.py --case" in wf:
        raise RuntimeError("old direct runner or duplicate strict gate")
    # The wrapper owns the sole strict gate; historical seal and host setup are
    # byte-for-byte unmodified.
    oldtext=template.decode()
    if wf.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE",1)[0]!=oldtext.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE",1)[0] or wf.split("phase=SEAL",1)[1]!=oldtext.split("phase=SEAL",1)[1]:
        raise RuntimeError("toolchain or seal drift")
    out=out.resolve()
    repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output must be outside checkout")
    target=out/NEW
    for component in (out/".github",out/".github/workflows"):
        if component.is_symlink():raise RuntimeError("unsafe output path")
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(wf)
    print("parent",parent,"path",NEW,"message",MESSAGE)
    print("depth",depth,"parent distances",values,"pins",len(inputs),"workflow",digest(wf.encode()))
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();build(a.parent,a.out)
