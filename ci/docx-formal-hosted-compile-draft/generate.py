from pathlib import Path
import argparse,re,textwrap
p=argparse.ArgumentParser()
p.add_argument("--parent", required=True)
p.add_argument("--distance", required=True,type=int)
p.add_argument("--out", required=True,type=Path)
a=p.parse_args()
assert re.fullmatch(r"[0-9a-f]{40}",a.parent) and 512<=a.distance<1024
root=Path(__file__).resolve().parent
script=(root/'workflow.sh').read_text()
pbx=(root/'pbxcheck.py').read_text()
script=script.replace('phase=PBX\n','phase=PBX\ncat > "$temp/pbxcheck.py" <<\'PYTHON_PBX\'\n'+pbx+'PYTHON_PBX\n')
prolog="""name: Exact formal hosted DOCX compile only
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [.github/workflows/duo-docx-formal-hosted-compile-v1.yml]
permissions: {}
concurrency:
  group: duo-f04-independent-host-273
  cancel-in-progress: false
jobs:
  compile:
    if: >-
      success() && !cancelled() && github.repository == 'jinzhx2026/duo-reader' &&
      github.event.repository.private == false && github.ref == 'refs/heads/codex/shelf-atlas-273' &&
      github.run_attempt == '1' && github.event.before == '__EXACT_PARENT__' &&
      github.event.head_commit.message == 'Compile exact formal DOCX hosted case only [duo-docx-formal-hosted-compile-v1]'
    runs-on: xcode-27
    timeout-minutes: 30
    steps:
      - name: Exact Xcode 27.3 hosted compile without runtime
        shell: bash
        run: |
"""
raw=(prolog+textwrap.indent(script,'          ')).replace('__EXACT_PARENT__',a.parent).replace('__FORMAL_DISTANCE__',str(a.distance))
with a.out.open('x') as f: f.write(raw)
