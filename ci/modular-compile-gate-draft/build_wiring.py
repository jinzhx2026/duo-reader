"""Dormant one-workflow six-module compile-only generator; no activation."""
import argparse,hashlib,json,re,subprocess as sp
from pathlib import Path
NEW=".github/workflows/duo-six-module-compile-only.yml"
MESSAGE="Compile six frozen independent modules and Swift fixtures only [duo-six-module-compile]"
DIR="ci/modular-compile-gate-draft"
FROZEN="32783c9084f9c797e7d42e445ce0e027c87b1001"
TREE="b958971ea04a985e7023d2df8a3bcf5de4310d95"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
BASELINES=("de2f9c57f752ec1bc0b961b2becc6a8107b866e5",BASE,FROZEN)
PINS={DIR+"/gate.py":"032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4",DIR+"/compile.py":"dc90402452d587e6e127b69478373c435a73629198d4365a6447cab232554321",DIR+"/manifest.json":"ca139eb274e6c799f34fcda7712cf08045ec7e328bb4ea249a28a3c40a4d854c",DIR+"/test_gate.py":"ded919b6d064a47ce8ad2fe3d6c0888f579a5853dee50f1a66a607842871a81e"}
def git(*a):return sp.check_output(["git","--no-replace-objects",*a])
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(ref,path):
    row=git("ls-tree","-z",ref,"--",path)
    if not re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path.encode())+rb"\0",row):raise RuntimeError("unsafe input "+path)
    return git("show",ref+":"+path)
def build(parent,out):
    if not re.fullmatch(r"[a-f0-9]{40}",parent) or git("rev-parse",parent).decode().strip()!=parent:raise RuntimeError("exact parent")
    if git("rev-parse","--is-shallow-repository").strip()!=b"false":raise RuntimeError("complete history required")
    if git("ls-tree",parent,"--",NEW):raise RuntimeError("workflow exists")
    if git("show","-s","--format=%T",FROZEN).decode().strip()!=TREE:raise RuntimeError("frozen tree drift")
    if git("diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"):raise RuntimeError("formal product drift")
    values={}
    for ref in BASELINES:
        git("merge-base","--is-ancestor",ref,parent);values[ref]=int(git("rev-list","--count",ref+".."+parent))
    depth=next((d for d in (128,256) if max(values.values())+2<=d),None)
    if depth is None:raise RuntimeError("bounded history unavailable")
    pins=dict(PINS);raw=blob(parent,DIR+"/manifest.json")
    if sha(raw)!=PINS[DIR+"/manifest.json"]:raise RuntimeError("manifest drift")
    m=json.loads(raw);pins.update(m["fixtures"])
    for module in m["modules"]:
        for step in module["steps"]:pins[step["path"]]=step["sha256"]
    for p,h in pins.items():
        if sha(blob(parent,p))!=h or p not in PINS and sha(blob(FROZEN,p))!=h:raise RuntimeError("frozen input drift "+p)
    lines=["name: Six independent modules compile only","'on':","  push:","    branches: [codex/shelf-atlas-273]",f"    paths: [{NEW}]","permissions: {}","concurrency:","  group: duo-d09-root-273","  cancel-in-progress: false","jobs:","  compile:","    if: >-",
    "      github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false &&","      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&",f"      github.event.before == '{parent}' &&",f"      github.event.head_commit.message == '{MESSAGE}'","    runs-on: xcode-27","    timeout-minutes: 60","    steps:","      - name: Source fixtures and one compile only","        env:","          RECIPIENT: age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg","        shell: bash","        run: |",
    "          set +x","          set -euo pipefail","          umask 077","          exec 3>&1","          exec >/dev/null 2>&1","          phase=INPUTS","          trap 'printf \"%s FAIL\\n\" \"$phase\" >&3' ERR",'          test -z "$(printenv RUNNER_DEBUG || true)"',
    '          temp=$(mktemp -d "$RUNNER_TEMP/modules.XXXXXXXX")',"          trap 'cd /; rm -rf -- \"$temp\"' EXIT",'          cd "$temp"',"          export GIT_TERMINAL_PROMPT=0","          git init -q repo","          cd repo",f'          git -c credential.helper= fetch -q --no-tags --depth={depth} https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"',
    "          git checkout -q --detach FETCH_HEAD",'          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"',f"          base={parent}",f'          test "$(git show -s --format=%P HEAD)" = "{parent}"',"          # BEGIN PINNED BASELINE ANCESTRY"]
    for ref,n in values.items():lines.extend([f"          git cat-file -e {ref}^{{commit}}",f"          git merge-base --is-ancestor {ref} HEAD",f'          test "$(git rev-list --count {ref}..HEAD)" = "{n+1}"'])
    lines+=["          # END PINNED BASELINE ANCESTRY","          cat > ../inputs <<'END'"]+[f"          {h}  {p}" for p,h in sorted(pins.items())]+[
    "          END",f"          printf '%s\\n' {NEW} > ../allow",'          git diff --name-only "$base" HEAD | LC_ALL=C sort | cmp - ../allow',f'          test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "{NEW}"','          test -z "$(git diff --name-only --diff-filter=DRT "$base" HEAD)"',
    "          shasum -a 256 -c ../inputs",f"          python3 -I -B -m unittest discover -s {DIR} -p test_gate.py -v 3>&-",f'          python3 -I -B {DIR}/gate.py check --ref "$GITHUB_SHA" 3>&-',"          printf 'MODULE_SOURCE_REGRESSIONS OK\\n' >&3",
    "          phase=PREPARE",f'          python3 -I -B {DIR}/gate.py prepare --ref "$GITHUB_SHA" 3>&-',"          printf 'SIX_MODULE_SOURCE_ONLY OK\\n' >&3",
    "          phase=ENCRYPTOR",
    "          curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz",
    "          echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -",
    "          tar -C .. -xzf ../age.tgz age/age",
    '          test "$(../age/age --version)" = v1.3.1',
    "          phase=FIXTURES_AND_COMPILE",
    "          result=pass",
    '          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 \\',
    '            DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer GIT_TERMINAL_PROMPT=0 \\',
    f'            python3 -I -B {DIR}/compile.py --ref "$GITHUB_SHA" > ../compile.log 2>&1 3>&- || result=fail',
    "          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$' ../compile.log >&3 || true",
    "          if ! grep -qx 'SIX MODULES FIXTURES AND COMPILE ONLY OK' ../compile.log; then result=fail; fi",
    "          phase=DIAGNOSTICS_ENCRYPT",
    '          mkdir -m 700 "$RUNNER_TEMP/module-compile-transfer"',
    "          python3 -I -B - 3>&- <<'PY_DIAGNOSTICS'",
    "          from pathlib import Path",
    "          import stat",
    "          p=Path('../compile.log')",
    "          st=p.lstat()",
    "          if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size<=0: raise SystemExit(1)",
    "          limit=16<<20",
    "          with p.open('rb') as source,Path('../diagnostics.log').open('xb') as output:",
    "              if st.st_size<=2*limit: output.write(source.read(2*limit))",
    "              else:",
    "                  output.write(source.read(limit))",
    "                  output.write(b'\\n[private compiler log bounded: middle omitted]\\n')",
    "                  source.seek(-limit,2); output.write(source.read(limit))",
    "          PY_DIAGNOSTICS",
    '          ../age/age --encrypt --recipient "$RECIPIENT" -o "$RUNNER_TEMP/module-compile-transfer/diagnostics.age" < ../diagnostics.log 3>&-',
    '          test -s "$RUNNER_TEMP/module-compile-transfer/diagnostics.age"',
    '          test -f "$RUNNER_TEMP/module-compile-transfer/diagnostics.age" && test ! -L "$RUNNER_TEMP/module-compile-transfer/diagnostics.age"',
    '          printf "ENCRYPTED_COMPILE_DIAGNOSTICS %s\\n" "$(shasum -a 256 "$RUNNER_TEMP/module-compile-transfer/diagnostics.age" | cut -d\' \' -f1)" >&3',
    '          if [[ "$result" == fail ]]; then touch "$RUNNER_TEMP/module-compile-failed"; else printf "SIX_MODULE_FIXTURES_AND_COMPILE_ONLY OK\\n" >&3; fi',
    "      - name: Transfer only encrypted compile diagnostics",
    "        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9",
    "        with:",
    "          name: six-module-compile-diagnostics-"+"$"+"{{ github.run_id }}",
    "          path: "+"$"+"{{ runner.temp }}/module-compile-transfer/diagnostics.age",
    "          retention-days: 1",
    "          compression-level: 0",
    "          if-no-files-found: error",
    "      - name: Preserve compile-only outcome",
    "        shell: bash",
    '        run: test ! -e "$RUNNER_TEMP/module-compile-failed"']
    text="\n".join(lines)+"\n";out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output outside checkout")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(text)
    print(parent,depth,len(pins),sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();build(a.parent,a.out)
