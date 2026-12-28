"""One dormant pure E07 Linux Swift job; no dispatch or model."""
import argparse,hashlib,re,subprocess as sp,types,sys
from pathlib import Path
DIR='ci/e07-observed-readiness-linux-draft';SOURCE='ci/e07-observed-readiness-draft'
FREEZE='d87b06acdc4ced6a39da429249213ecee0ff179a';TREE='109404dd142c7eaed15d7fd7f2a39224f353cda9'
TEMPLATE='.github/workflows/duo-docx-same-paragraph-linux-v1.yml';TEMPLATE_SHA='5c6438cb51bc7e01d2267fd7bd06ef0c7e78e90fdf8456f64e7f351fa83069f0';TEMPLATE_REF='92bc838a4d80b23da7fd6cfe6f15f570fdb33242';TEMPLATE_TREE='ee834f39f7336f974e2c0128f185727d06183b99'
OLD_MESSAGE='Test exact pure Swift DOCX same-paragraph anchor on Linux [duo-docx-same-paragraph-linux-v1]';OLD_PARENT='9240299ed7240d3b01b26808730d15cccaffd3fb'
OLD_GEN='ci/e07-admission-36-workflow-draft/generate.py';OLD_GEN_SHA='c314cd02670998003de045ff88b60de5ecefc3b0cf1b5f1a8b9f9a1ae90bab44'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';OLDEST='de2f9c57f752ec1bc0b961b2becc6a8107b866e5';FORMAL_PATHS=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
NEW='.github/workflows/duo-e07-observed-readiness-linux-v1.yml';MESSAGE='Test exact E07 observed readiness with pure Swift Linux [duo-e07-observed-readiness-linux-v1]'
DEPTH=1024;RESERVE=8
FILES=('README.md','generate.py','test_wiring.py')
SOURCE_FILES=('README.md','check.py','manifest.json','observed-readiness.patch','ObservedReadinessTests.swift','test_source.py')
HELPER_SHA='b5b331349f400e66ff9d966106618024416874e4cfcc5f31b0f00e4d13171ba0';FIXTURE_SHA='fa2963cd632e745b44ee05dab1c05be90123d7d10064fcdcd6b020e3f2533aa7'
def need(a,b):
 if not a:raise ValueError(b)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree','-z',ref,'--',p)
def blob(repo,ref,p):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row(repo,ref,p)),'exact regular pin '+p);return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def freeze(repo,ref,tree,parent):
 need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact freeze tree');git(repo,'merge-base','--is-ancestor',ref,parent)
def reserve(counts):need(max(counts.values())+RESERVE<DEPTH,'strict shallow depth reserve')
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent,'exact parent')
 need(not row(repo,parent,NEW),'new workflow already exists')
 for ref,tree in ((FREEZE,TREE),(TEMPLATE_REF,TEMPLATE_TREE)):freeze(repo,ref,tree,parent)
 # Complete all required historical ancestry, including the exact known
 # earliest gate distance; no need for unrelated older objects in generator.
 need(int(git(repo,'rev-list','--count',OLDEST+'..'+FREEZE))==716,'exact historical base length')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_PATHS),'formal source drift')
 raw=blob(repo,TEMPLATE_REF,TEMPLATE);need(sha(raw)==TEMPLATE_SHA and blob(repo,parent,TEMPLATE)==raw,'exact actual Linux template')
 oldraw=blob(repo,FREEZE,OLD_GEN);need(sha(oldraw)==OLD_GEN_SHA and blob(repo,parent,OLD_GEN)==oldraw,'exact previous dependency generator')
 old=types.ModuleType('frozen_admission_pins');exec(compile(oldraw,OLD_GEN,'exec'),old.__dict__)
 actual=old.ACTUAL;freeze(repo,actual,old.ACTUAL_TREE,parent)
 template=blob(repo,actual,old.TEMPLATE);need(sha(template)==old.TEMPLATE_SHA,'exact earlier actual36 template')
 pins={}
 for h,p in re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',template.decode(),re.M):
  need(p not in pins and sha(blob(repo,actual,p))==sha(blob(repo,parent,p))==h,'prior input drift '+p);pins[p]=h
 need(len(pins)==126,'exact base126 dependencies')
 for p,h in old.PINS.items():
  need(pins.get(p,h)==h and sha(blob(repo,FREEZE,p))==sha(blob(repo,parent,p))==h,'exact prior E07 support '+p);pins[p]=h
 need(len(pins)==146,'exact transitive prior146')
 for p,h in ((TEMPLATE,TEMPLATE_SHA),(OLD_GEN,OLD_GEN_SHA)):
  need(p not in pins,'distinct outer template pin');pins[p]=h
 need(row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_FILES},'exact frozen six files')
 for n in SOURCE_FILES:
  p=SOURCE+'/'+n;b=blob(repo,FREEZE,p);need(blob(repo,parent,p)==b,'exact frozen file');pins[p]=sha(b)
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact own package')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact own bytes');pins[p]=sha(b)
 need(len(pins)==157,'exact157 total pins')
 refs={r for r in re.findall(r'^          git cat-file -e ([a-f0-9]{40})\^\{commit\}$',template.decode(),re.M)}
 need(len(refs)==20 and OLDEST in refs and FORMAL in refs,'exact historical ancestor inventory')
 trees={FREEZE:TREE,TEMPLATE_REF:TEMPLATE_TREE,actual:old.ACTUAL_TREE,old.SOURCE_FREEZE:old.SOURCE_TREE,old.CHAR_RUN_FREEZE:old.CHAR_RUN_TREE,old.ADMIT_FREEZE:old.ADMIT_TREE,old.FREEZE:old.TREE,old.BOOT_FREEZE:old.BOOT_TREE}
 for r,t in trees.items():freeze(repo,r,t,parent)
 refs.update(trees);counts={}
 for r in sorted(refs):
  git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 reserve(counts)
 text=raw.decode();text=once(text,TEMPLATE,NEW,2);text=once(text,OLD_MESSAGE,MESSAGE,2);text=once(text,OLD_PARENT,parent,2)
 text=once(text,'name: Exact DOCX same-paragraph pure Swift Linux','name: Exact E07 observed readiness pure Swift Linux')
 text=once(text,'DOCX SAME PARAGRAPH LINUX','E07 OBSERVED READINESS LINUX',6)
 text=once(text,'docx-same-paragraph.XXXXXXXX','e07-readiness.XXXXXXXX')
 a='          git merge-base --is-ancestor "$formal" HEAD\n';start=text.index(a);end=text.index("          printf 'E07 OBSERVED READINESS LINUX INPUTS OK",start)
 body=''.join(f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n}"\n' for r,n in sorted(counts.items()))+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in sorted(trees.items()))
 body+='          git diff --quiet "$formal" HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 for p in ('ci',*FORMAL_PATHS):body+=f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n'
 body+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+"          END\n          sha256sum -c ../inputs\n"
 body+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 body+=f'''          test -z "$(find {SOURCE} {DIR} -type l -print)"
          mkdir "$tmp/isolated"
          export TMPDIR="$tmp" PYTHONDONTWRITEBYTECODE=1
          python3 -B {SOURCE}/test_source.py "$PWD" -q 3>&-
          python3 -I -B - "$GITHUB_SHA" "$tmp/isolated" 3>&- <<'PY_SOURCE'
          import importlib.util, pathlib, sys, hashlib
          root=pathlib.Path.cwd().resolve()
          out=pathlib.Path(sys.argv[2]).resolve()
          spec=importlib.util.spec_from_file_location('exact_readiness',root/'{SOURCE}/check.py')
          m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
          manifest,_,final,fixture=m.load(root,sys.argv[1])
          for name,raw,expected in (
              ('LocalInsightRequest.swift',final['DuoReader/LocalInsightRequest.swift'],'{HELPER_SHA}'),
              ('ObservedReadinessTests.swift',fixture,'{FIXTURE_SHA}')):
              if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('exact derived source')
              with (out/name).open('xb') as f:f.write(raw)
          PY_SOURCE
          test -z "$(git status --short --untracked-files=all)"
'''
 text=text[:start]+body+text[end:]
 start=text.index('          phase=SYNTHETIC\n')
 text=text[:start]+'''          phase=SWIFT_COMPILE
          cd "$tmp/isolated"
          mkdir "$tmp/module-cache" "$tmp/isolated-home"
          test "$(find . -maxdepth 1 -type f | wc -l)" = 2
          env -i HOME="$tmp/isolated-home" PATH="$PATH" TMPDIR="$tmp" LANG=C.UTF-8 "$sw" -module-cache-path "$tmp/module-cache" LocalInsightRequest.swift ObservedReadinessTests.swift -o readiness-test 3>&-
          test -x readiness-test
          printf 'E07 OBSERVED READINESS LINUX SWIFT COMPILE OK\\n' >&3
          phase=SWIFT_TEST
          result="$(env -i HOME="$tmp/isolated-home" PATH="$PATH" TMPDIR="$tmp" LANG=C.UTF-8 ./readiness-test 3>&-)"
          test "$result" = E07_OBSERVED_READINESS_ONLY_OK
          printf 'E07 OBSERVED READINESS LINUX SWIFT TEST OK\\n' >&3
'''
 need(text.count('swiftc')==1 and text.count('LocalInsightRequest.swift ObservedReadinessTests.swift')==1 and 'actions/' not in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'one pure synthetic workflow')
 return text,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact one workflow mode/bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('E07_READINESS_LINUX_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
