"""Dormant standalone synthetic recorder control exact one-path activation binder."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
INITIAL='2e56887ecb1f38668add467d597639defee0f10e';INITIAL_TREE='ae69c2832e9934d8a916efc7399949d29b573bed'
FREEZE='04c3432358d6cd2717ce492d5415764a160a8deb';TREE='1a7a959b0725070f93b4bc1acd082e7b9dfb2a24'
V5='207750b3958741bd0df1f4a4a2480ffc0af77223';V5_TREE='01d95d29179ded9d04ba890a580d80e4eb63556d'
V5_WORKFLOW='.github/workflows/duo-native-pose-mapping-metal-v5-d09.yml';V5_SHA='e2df20636d07bce0d1dd515d9828457f9757dbb4238c1640f6fdb63c83e9ad96'
TEMPLATE_COMMIT='ee6597b9023e0be69fea807902d612cfa8a812cf';TEMPLATE_TREE='1a1c07afcd17f34d28d1642a0a1dc1836188bb17';TEMPLATE='.github/workflows/duo-epub16-prequit-original-v1.yml'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
SOURCE='ci/recorder-transport-control-draft';DIR='ci/recorder-transport-outer-draft';FILES=('README.md','generate.py','test_wiring.py');NEW='.github/workflows/duo-recorder-transport-control-v1.yml';MESSAGE='Observe standalone native original recorder transport control [duo-recorder-transport-control-v1]'
SOURCE_PINS={'README.md':'f5013087493d2329cbb1cda8a794f9a280184af0deddf770a19b1ab486f3acd1','Surface.swift':'87261b10b9255d209aa64f183497fc854c153efdf37df8da41440c8a8174b201','TransportTests.swift':'e82472a0ce48ddb1d535e4dbef1ffa5049a7fd10e5bf858fc6e6a003d07a950a','control.py':'6a4aec50ef875a7383250a75994be7e4dbca684cf70f558b27d245a83bebed3e','pack_worker.py':'e5abb591615748a742e786a83900fc5a11614ea6d7f70e3b95805ebe38156e6b','project.yml':'9b374232c8504aeefda027622ff4faa488b7ef0ff160e9355d91eb60548f4386','receipt.py':'b26ab5f0eaccfec832cb5041ed0571f2438feaa98539c666c0f02159c3a861fd','run.py':'7b04a8c534b97e6d85916733a78494d3cbfbbb4d359591573df492c2f7fafb3c','test_control.py':'f3505f212b4059b6ce4d358b015c1b5d91a9e2c09062e0b1f4d644c5bf5d026e'}
SUPPORT=('ci/compile_inner_ticks.py','ci/duo-pose-metal-prefix-v5-draft/run.py','ci/duo-pose-metal-toolchain-draft/run.py','ci/duo-pose-runtime-install-draft/run.py','ci/record_phone_layout.py','ci/record_shelf76.py','ci/phone_decode.swift','ci/d09_original_gate.py','ci/original_sample_table.py','ci/d09/d09.py','ci/start-ab/ab.py','ci/cancel-decoder-preflight-draft/decoder.py','ci/epub16-boundary-recovery-draft/capture.py','ci/archive-live-generated-v5-draft/structural.py','ci/epub-targeted-boot-receipt-draft/receipt.py','ci/pdf-deadline-outer-draft/outer.py','ci/archive-live-generated-v5-draft/cipher_sha.py')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p)
def blob(repo,ref,p):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\n',row(repo,ref,p)),'regular exact blob '+p)
 return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact template anchor '+a[:80]);return t.replace(a,b)
def between(t,a,b):
 need(t.count(a)==t.count(b)==1,'exact template delimiters');i=t.index(a)+len(a);j=t.index(b,i);return t[:i],t[i:j],t[j:]
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full history exact parent')
 need(not row(repo,parent,NEW),'duplicate activation')
 for r,t in ((INITIAL,INITIAL_TREE),(FREEZE,TREE),(V5,V5_TREE),(TEMPLATE_COMMIT,TEMPLATE_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'official freeze tree');git(repo,'merge-base','--is-ancestor',r,parent)
 need(git(repo,'show','-s','--format=%P',INITIAL).decode().strip()==V5,'initial exact parent')
 need(row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact corrected package')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact package file inventory')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'no formal source drift')
 pins={}
 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(sha(blob(repo,parent,p))==h,'corrected source hash');pins[p]=h
 for p in (*SUPPORT,TEMPLATE,V5_WORKFLOW):
  data=blob(repo,parent,p);need(data==blob(repo,INITIAL,p),'unchanged runtime dependency '+p);pins[p]=sha(data)
 need(pins[V5_WORKFLOW]==V5_SHA and blob(repo,TEMPLATE_COMMIT,TEMPLATE)==blob(repo,parent,TEMPLATE),'exact actual template sources')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact outer package inventory')
 for n in FILES:
  p=DIR+'/'+n;data=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==data,'own source drift');pins[p]=sha(data)
 text=blob(repo,TEMPLATE_COMMIT,TEMPLATE).decode()
 a,_,b=between(text,'          # BEGIN PINNED BASELINE ANCESTRY\n','          # END PINNED BASELINE ANCESTRY')
 refs=(FORMAL,INITIAL,FREEZE,V5,TEMPLATE_COMMIT);chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={r:chain.index(r)+1 for r in refs};need(max(counts.values())+8<512,'bounded exact shallow history')
 guard=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 guard+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n' for r,t in ((INITIAL,INITIAL_TREE),(FREEZE,TREE),(V5,V5_TREE),(TEMPLATE_COMMIT,TEMPLATE_TREE)))
 text=a+guard+b
 # Keep exact trigger and private transfer primitives; replace unrelated old product gates.
 a,_,b=between(text,'          # END PINNED BASELINE ANCESTRY\n','          phase=ENCRYPTOR\n')
 # Old product formal tree is immutable; runtime requires exact full CI and formal subtree blobs.
 direct=f'''          test "$(git show -s --format=%B HEAD)" = '{MESSAGE}'
          test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf 'A\\t{NEW}')"
          test "$(git ls-tree HEAD -- {NEW} | cut -d' ' -f1)" = 100644
          test "$(git rev-parse HEAD:ci)" = "{git(repo,'rev-parse',parent+':ci').decode().strip()}"
'''
 for p in PRODUCT:direct+=f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n'
 direct+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+"          END\n"
 direct+=f'''          shasum -a 256 -c ../inputs
          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})
          test -z "$(find {SOURCE} {DIR} -type l -print)"
          test -z "$(git status --short --untracked-files=all)"
          export TMPDIR="$temp"
          phase=SOURCE
          python3 -B {SOURCE}/control.py source --repo "$PWD" 3>&-
          printf 'RECORDER TRANSPORT SOURCE OK\\n' >&3
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          phase=TOOLCHAIN
          python3 -I -B - 3>&- <<'PY'
          import importlib.util, pathlib, subprocess as sp, sys, json, types
          sys.path.insert(0,"ci")
          import compile_inner_ticks as c
          def load(path):
              m=types.ModuleType("preflight");m.__file__=str(path)
              exec(compile(path.read_bytes(),str(path),"exec"),m.__dict__);return m
          c.xcode()
          v5=load(pathlib.Path("ci/duo-pose-metal-prefix-v5-draft/run.py"))
          old=pathlib.Path(v5.OLD)
          metal=types.ModuleType("strict_metal");metal.__file__=str(old)
          exec(compile(v5.derive(old.read_bytes()),str(old),"exec"),metal.__dict__)
          def probe():
              p=sp.run(metal.PROBE,timeout=metal.PROBE_TIMEOUT,capture_output=True,text=True)
              return metal.metal_status(p.returncode,p.stdout,p.stderr)
          state=probe()
          if state=="missing":
              sp.run(metal.INSTALL,timeout=metal.INSTALL_TIMEOUT,check=True)
              state=probe()
          if state!="ready":raise SystemExit(1)
          # c.metal() includes broad fallback; use only its exact post-readiness probe.
          sdk=["--sdk","iphonesimulator"]
          c.run("xcrun","--no-cache",*sdk,"metal","--version")
          c.run("xcrun",*sdk,"metal","--version")
          pathlib.Path("../probe.metal").write_text("#include <metal_stdlib>\\nusing namespace metal;\\nkernel void probe(device uint *v [[buffer(0)]]) {{ v[0]=1u; }}\\n")
          c.run("xcrun",*sdk,"metal","-c","-target","air64-apple-ios27.3-simulator","../probe.metal","-o","../probe.air")
          c.run("xcrun",*sdk,"metallib","../probe.air","-o","../probe.metallib")
          c.need(pathlib.Path("../probe.metallib").stat().st_size>0)
          c.generator_fetch();c.generator_install()
          PY
          printf 'TOOLCHAIN OK\\n' >&3
          phase=RUNTIME
          python3 -I -B - 3>&- <<'PY'
          import json,subprocess as sp,types,pathlib
          path=pathlib.Path("ci/duo-pose-runtime-install-draft/run.py")
          m=types.ModuleType("strict_runtime");m.__file__=str(path);exec(compile(path.read_bytes(),str(path),"exec"),m.__dict__)
          def state():return m.runtime_state(json.loads(sp.check_output(m.LIST,timeout=45)))
          result=state()
          if result in ("missing","unavailable"):
              sp.run(m.INSTALL,check=True,timeout=m.TIMEOUT);result=state()
          if result!="ready":raise SystemExit(1)
          PY
          printf 'RUNTIME OK\\n' >&3
'''
 text=a+direct+b
 # Exact old private transfer, independent native sender and synthetic receipt identity.
 a,_,b=between(text,'          phase=AGE_REGRESSIONS\n','          phase=SEAL\n')
 text=a+f'''          env EPUB16_TEST_AGE="$temp/age/age" EPUB16_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -B {SOURCE}/test_control.py -v 3>&-
          test -z "$(git status --short --untracked-files=all)"
          phase=NATIVE
          status=0
          env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" \\
            LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" \\
            GIT_TERMINAL_PROMPT=0 python3 -B {SOURCE}/run.py --repo "$PWD" --work "$temp/diagnostic" --xcodegen "$temp/xcodegen-dist/xcodegen/bin/xcodegen" --cipher "$transfer/object.age" --age "$temp/age/age" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&- || status=$?
          test "$status" = 0 || test "$status" = 1
          if [[ "$status" == 1 ]]; then touch "$transfer/failed"; fi
'''+b
 text=once(text,'name: EPUB16 prequit witness and exact original coverage','name: Standalone native original recorder transport control (diagnostic only)')
 text=once(text,TEMPLATE,NEW,1) if text.count(TEMPLATE)==1 else text.replace('paths: ['+TEMPLATE+']','paths: ['+NEW+']')
 text=once(text,'a736bfd8addd488d0237b5de1ecd7650596ce2d4',parent,3)
 text=once(text,'Verify targeted EPUB16 prequit witness with exact original coverage [duo-epub16-prequit-original-v1]',MESSAGE)
 text=once(text,'epub16-prequit-transfer-','recorder-transport-control-transfer-',3);text=once(text,'epub16-prequit.XXXXXXXX','recorder-transport-control.XXXXXXXX');text=once(text,'name: epub16-prequit-original-v1-','name: recorder-transport-control-v1-');text=once(text,'EPUB16 PREQUIT CIPHERTEXT SHA256','RECORDER TRANSPORT CIPHERTEXT SHA256')
 need(text.count('actions/upload-artifact@')==1 and text.count(SOURCE+'/run.py --repo')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text and 'epub16-prequit-receipt-draft/run.py --repo' not in text,'sole synthetic native sender')
 return text,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent);need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct activation')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact single path/bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('RECORDER_TRANSPORT_CONTROL_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
