"""Dormant exact future direct-child workflow renderer; no activation."""
import argparse, hashlib, re, subprocess as sp, sys
from pathlib import Path
DIR = "ci/markdown-feff-apple-outer-draft"
SRC = "ci/markdown-feff-nonempty-boundary-draft"
NEW = ".github/workflows/duo-markdown-feff-apple-v1.yml"
MESSAGE = "Verify standalone Markdown FEFF parser boundaries on Apple [duo-markdown-feff-apple-v1]"
OLD = ".github/workflows/duo-markdown-snapshot-admission-apple-v1.yml"
OLD_MESSAGE = "Verify standalone Markdown snapshot admission on Apple [duo-markdown-snapshot-apple-v1]"
ACT = "eefa510a377c19fa2495d66bb46d04f649c43205"
OLD_PARENT = "91c796d4ef491f81b638288e59c3face2bc04415"
ACT_SHA = "1d98f1e868d7c0a820eb628098954a51ed15e9fccf94bc61ccb9ac6ea41c0be1"
FREEZE = "bab310cfc0d9e7c48d23dbdc93fbf5f27bd1e620"
BASE = "1cede001a6f0767e31b81f4980e47b206ff31c60"
PARSER = "ci/markdown-local-preview-draft/MarkdownPreview.swift"
PARSER_SHA = "e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20"
PINS = {
 "README.md": "3e8b9dab7e936d5525982140bd8935bcdebb11a08bf7be7b0cb7cc06d3de7912",
 "derive.py": "ff60002e79f305f70b42cc8dbc174bf03c0d463fe6d56d1575712bf89a3b1c21",
 "main.swift": "c337f6db89a4cd4d30cb1b3509448ccb2a62c836f7761d175512273af1e750cf",
}
FILES = ("README.md", "execute.py", "generate.py", "test_generate.py")
def need(ok):
 if not ok: raise ValueError("exact guard")
def sha(raw): return hashlib.sha256(raw).hexdigest()
def git(repo, *a): return sp.check_output(["git", "--no-replace-objects", "-C", str(repo), *a], timeout=120)
def text(repo, *a): return git(repo, *a).decode().strip()
def blob(repo, ref, path):
 need(re.fullmatch(r"100644 blob [a-f0-9]{40}\t" + re.escape(path), text(repo, "ls-tree", ref, "--", path)))
 return git(repo, "show", ref+":"+path)
def once(s, a, b, n=1):
 need(s.count(a)==n); return s.replace(a,b)
def render(repo, parent):
 repo = Path(repo).resolve()
 need(re.fullmatch("[a-f0-9]{40}",parent) and text(repo,"rev-parse","--is-shallow-repository")=="false")
 need(not text(repo,"ls-tree",parent,"--",NEW) and not text(repo,"log","--format=%H",ACT+".."+parent,"--",OLD,NEW))
 need(not git(repo,"diff","--name-status",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"))
 need(text(repo,"show","-s","--format=%P",ACT)==OLD_PARENT and text(repo,"show","-s","--format=%B",ACT)==OLD_MESSAGE and text(repo,"diff","--no-renames","--name-status",OLD_PARENT,ACT)=="A\t"+OLD)
 old=blob(repo,ACT,OLD);need(sha(old)==ACT_SHA and old==blob(repo,parent,OLD))
 need(set(text(repo,"ls-tree","-r","--name-only",parent,"--",SRC).splitlines())=={SRC+"/"+n for n in PINS})
 need(git(repo,"ls-tree","-r",FREEZE,"--",SRC)==git(repo,"ls-tree","-r",parent,"--",SRC))
 guards=""
 pins={OLD:ACT_SHA,PARSER:PARSER_SHA}
 need(sha(blob(repo,ACT,PARSER))==PARSER_SHA and sha(blob(repo,parent,PARSER))==PARSER_SHA)
 for n,h in PINS.items():
  p=SRC+"/"+n;need(sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h);pins[p]=h
 need(set(text(repo,"ls-tree","-r","--name-only",parent,"--",DIR).splitlines())=={DIR+"/"+n for n in FILES})
 need(blob(repo,parent,DIR+"/generate.py")==Path(__file__).read_bytes())
 for n in FILES:
  p=DIR+"/"+n;pins[p]=sha(blob(repo,parent,p))
 for ref in (BASE,OLD_PARENT,ACT,FREEZE):
  git(repo,"merge-base","--is-ancestor",ref,parent)
  c=int(text(repo,"rev-list","--count",ref+".."+parent))+1
  need(c+8<1024)
  guards+=f'          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{c}"\n          test "$(git rev-parse {ref}^{{tree}})" = "{text(repo,"rev-parse",ref+"^{tree}")}"\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{text(repo,"rev-parse",parent+":ci")}"\n'
 guards+=f'          git ls-tree -r HEAD -- {SRC} | cmp - <(git ls-tree -r {FREEZE} -- {SRC})\n'
 # Exact old shell setup and bounded fetch, with only new identity and path.
 head=old.decode().split('          cd "$work"\n',1)[0]
 need(head.count(OLD)==3 and head.count(OLD_MESSAGE)==2)
 head=head.replace(OLD,NEW).replace(OLD_MESSAGE,MESSAGE).replace(OLD_PARENT,parent)
 head=once(head,'2d9d6c2d9998f2a417982fa79a89345100a6ca3f',text(repo,"rev-parse",parent+"^{tree}"))
 head=once(head,"Standalone Markdown snapshot admission on Apple","Standalone Markdown FEFF parser boundaries on Apple")
 head=once(head,"Exact public synthetic Foundation and CryptoKit snapshot cases only","Exact four public synthetic Foundation and CryptoKit FEFF cases")
 head=head.replace("MARKDOWN SNAPSHOT","MARKDOWN FEFF").replace("docx-renamed-searchpath.","markdown-feff.")
 head=head.replace("EPHEMERAL SCRATCH RETAINED","DIRECT COMMAND OBSERVATION ONLY SCRATCH RETAINED")
 head=once(head,"stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True","stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True")
 old_boot='''          set -euo pipefail
          deadline="$(python3 -I -B -c 'import time; print(time.monotonic()+720)')"
          exec 3>&1
          exec >/dev/null 2>&1
          umask 077
          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 PYTHONDONTWRITEBYTECODE=1
          phase=SOURCE
          trap 'printf "MARKDOWN FEFF %s BLOCKED\\n" "$phase" >&3' ERR
          test -z "${RUNNER_DEBUG:-}"
'''
 new_boot='''          set -euo pipefail
          exec 3>&1
          exec >/dev/null 2>&1
          umask 077
          phase=SOURCE
          trap 'printf "MARKDOWN FEFF %s BLOCKED\\n" "$phase" >&3' ERR
          test -z "${RUNNER_DEBUG:-}"
          while IFS= read -r variable; do
            case "$variable" in
              PATH|RUNNER_TEMP|RUNNER_ENVIRONMENT|GITHUB_SHA) ;;
              *) unset "$variable" ;;
            esac
          done < <(compgen -e)
          export LANG=en_US.UTF-8 GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 PYTHONDONTWRITEBYTECODE=1
          export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
          deadline="$(python3 -I -B -c 'import time; print(time.monotonic()+720)')"
'''
 head=once(head,old_boot,new_boot)
 head=once(head,'          mkdir "$work/repo" "$work/tmp"\n          export TMPDIR="$work/tmp"\n','          mkdir "$work/repo" "$work/tmp" "$work/home"\n          export TMPDIR="$work/tmp" HOME="$work/home"\n')
 checks="          cat > \"$work/inputs\" <<'PINS'\n"
 checks+="".join("          "+h+"  "+p+"\n" for p,h in sorted(pins.items()))
 checks+='          PINS\n          shasum -a 256 -c "$work/inputs"\n'
 tail=f'''          python3 -I -B {DIR}/execute.py source --repo "$PWD" --stage "$work/stage" --deadline "$deadline" >&3
          test -z "$(git status --porcelain --untracked-files=all)"
          phase=APPLE_STANDALONE
          python3 -I -B {DIR}/execute.py host --repo "$PWD" --stage "$work/stage" --work "$work/host" --deadline "$deadline" >&3
          shasum -a 256 -c "$work/inputs"
          complete=1
'''
 out=head+guards+checks+tail
 need("timeout-minutes: 12" in out and "runs-on: xcode-27" in out and "permissions: {}" in out and "cancel-in-progress: false" in out)
 need(not any(x in out for x in ("rm -rf","os.killpg(","upload-artifact","simctl","codesign","secrets.")))
 return out
def verify(repo,parent,child):
 need(text(repo,"show","-s","--format=%P",child)==parent and text(repo,"show","-s","--format=%B",child)==MESSAGE and text(repo,"diff","--no-renames","--name-status",parent,child)=="A\t"+NEW)
 need(blob(repo,child,NEW)==render(repo,parent).encode())
if __name__=="__main__":
 p=argparse.ArgumentParser()
 p.add_argument("repo",type=Path);p.add_argument("parent");p.add_argument("--verify-head");a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head)
 else:sys.stdout.write(render(a.repo,a.parent))
