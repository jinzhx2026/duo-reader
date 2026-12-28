"""Dormant B12 exact two-source Linux Swift workflow from actual E07 template."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
ACTUAL='fb2853f07093c4e3b60ae055b18c6cc98fad3a3e';ACTUAL_TREE='6ddf18b657cdfc80fbf8d440326c02b9be00efe6';ACTUAL_PARENT='b94f67d1dd1492567ab0578d8101b008aa795b90'
OLD='.github/workflows/duo-e07-observed-readiness-linux-v1.yml';OLD_SHA='400de50e1417c88d2d36ed6bf2bcfc3f15307f155c855d025931fc3b73c2ee3d'
OLD_MESSAGE='Test exact E07 observed readiness with pure Swift Linux [duo-e07-observed-readiness-linux-v1]'
NEW='.github/workflows/duo-b12-draft-selection-linux-v1.yml'
MESSAGE='Test exact B12 draft selection evidence with pure Swift Linux [duo-b12-draft-selection-linux-v1]'
DIR='ci/b12-draft-selection-evidence-draft'
BASE='47e6c9010b28607cfbc0658c33bac1b8da0b9458';BASE_TREE='8b64b4bc60b147d002b0b46ea5b827fd836a0201'
FREEZE='6172af80c4ea73003d17f61ee9c528db5e1f950e';TREE='8620ccd0bbbd1f7953b538db4fa0cdb3587d7571'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';FORMAL_TREE='bee549ee1df1ceaa7c6ca7d27088e8b2815ab907';DEPTH=1024
PINS={OLD:OLD_SHA,'DuoReaderUITests/DraftTests.swift':'1cf6c74e75ccb4e5b29f9e1067d21356445f10f75c4655c52f866216dba4334c','DuoReader/ReadingNote.swift':'bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a',
 DIR+'/README.md':'48fe0a57cb6e897e0e25452edf9a72cb65d4492c23d1153f5e114bbc06e01f13',
 DIR+'/DraftSelectionChecks.swift':'cd45d48e162324ea94bee0af955f8243740da579552ce46afa355b1519ab8b6e',
 DIR+'/DraftSelectionEvidence.swift':'e81b9fb61d1f7ec026e7833790827202160b368505041fbaa1eb3c36fc252998',
 DIR+'/check.py':'b227b43bede6bad2a96dca3cfe2be416817ffda55e2ef4b5d178b7535f015966',
 DIR+'/draft-selection.patch':'65585947c057557e54bf732940bf1854b78d0d9836e943b3d8f7c70e3614b9dc',
 DIR+'/test_check.py':'74ab1624a343cde3aceaaf8f3f4db821564165298ee4a1465ed0280062e2da0a'}
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects',*a],timeout=60)
def blob(ref,p):
 row=git('ls-tree','-z',ref,'--',p)
 need(re.fullmatch(rb'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(p.encode())+rb'\0',row) is not None,'exact regular input '+p)
 return git('show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact E07 template anchor '+a[:75]);return t.replace(a,b)
def render(parent):
 need(re.fullmatch('[0-9a-f]{40}',parent) and git('rev-parse',parent).decode().strip()==parent,'exact parent')
 need(not git('ls-tree',parent,'--',NEW),'new unique path')
 # A bounded planning clone is safe only when every shallow boundary is
 # at/before the formal anchor, so required post-formal counts are complete.
 if git('rev-parse','--is-shallow-repository').strip()==b'true':
  shallow=Path(git('rev-parse','--git-path','shallow').decode().strip());rows=shallow.read_text().splitlines()
  need(rows and all(re.fullmatch('[0-9a-f]{40}',r) for r in rows),'exact planning shallow boundary')
  for r in rows:git('merge-base','--is-ancestor',r,FORMAL)
 refs={FORMAL:FORMAL_TREE,BASE:BASE_TREE,FREEZE:TREE,ACTUAL:ACTUAL_TREE};values={}
 for r,tree in refs.items():
  need(git('rev-parse',r+'^{tree}').decode().strip()==tree,'exact frozen tree')
  git('merge-base','--is-ancestor',r,parent);values[r]=int(git('rev-list','--count',r+'..'+parent))+1
 need(max(values.values())+8<DEPTH,'bounded depth1024 insufficient')
 need(not git('diff','--name-only',FORMAL,parent,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'unchanged formal source')
 need(git('ls-tree','-r',parent,'--',DIR)==git('ls-tree','-r',FREEZE,'--',DIR),'exact B12 package tree')
 for p,h in PINS.items():
  r=ACTUAL if p==OLD else FREEZE if p.startswith(DIR+'/') else BASE
  need(sha(blob(r,p))==sha(blob(parent,p))==h,'exact new source pin '+p)
 need(git('show','-s','--format=%P',ACTUAL).decode().strip()==ACTUAL_PARENT and git('show','-s','--format=%B',ACTUAL).decode().rstrip('\n')==OLD_MESSAGE,'exact actual E07 trigger')
 raw=blob(ACTUAL,OLD);need(sha(raw)==OLD_SHA,'exact actual E07 workflow bytes');t=raw.decode()
 t=once(t,OLD,NEW,2);t=once(t,OLD_MESSAGE,MESSAGE,2);t=once(t,ACTUAL_PARENT,parent,2)
 t=once(t,'name: Exact E07 observed readiness pure Swift Linux','name: Exact B12 draft selection evidence pure Swift Linux')
 # Replace only historical E07-specific source/ancestry block, retaining
 # the actual free Linux isolation/toolchain shell before and after.
 a='          git merge-base --is-ancestor 00ec7470f84fe617cc4ff4787e0ddf0b47e31405 HEAD\n';b='          phase=TOOLCHAIN\n'
 need(t.count(a)==t.count(b)==1,'exact actual source block')
 prefix,tail=t.split(a,1);prior,tail=tail.split(b,1)
 need("LocalInsightRequest.swift" in prior and "E07 OBSERVED READINESS LINUX INPUTS OK" in prior,'actual old source-only scope')
 block=''
 for r,tree in refs.items():
  block+=f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{values[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{tree}"\n'
 block+='          git diff --quiet "$formal" HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 for p in ('ci','DuoReader','DuoReaderUITests','Config','Share','project.yml'):
  h=git('rev-parse',parent+':'+p).decode().strip()
  block+=f'          test "$(git rev-parse HEAD:{p})" = "{h}"\n'
 block+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(PINS.items()))+'          END\n          sha256sum -c ../inputs\n'
 block+=f'''          git ls-tree -r HEAD -- {DIR} | cmp - <(git ls-tree -r {FREEZE} -- {DIR})
          test -z "$(find {DIR} -type l -print)"
          mkdir "$tmp/isolated"
          export TMPDIR="$tmp" PYTHONDONTWRITEBYTECODE=1
          python3 -B {DIR}/test_check.py "$PWD" -q 3>&-
          python3 -I -B {DIR}/check.py "$PWD" --ref "$GITHUB_SHA" 3>&-
          python3 -I -B - "$tmp/isolated" 3>&- <<'PY_SOURCE'
          import pathlib,sys,hashlib
          root=pathlib.Path.cwd().resolve()
          out=pathlib.Path(sys.argv[1]).resolve()
          for name,expected in (
              ('DraftSelectionEvidence.swift','{PINS[DIR+'/DraftSelectionEvidence.swift']}'),
              ('DraftSelectionChecks.swift','{PINS[DIR+'/DraftSelectionChecks.swift']}')):
              p=root/'{DIR}'/name
              if p.resolve()!=p or not p.is_file() or p.stat().st_nlink!=1:raise ValueError('exact regular input')
              raw=p.read_bytes()
              if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('exact pure Swift source')
              with (out/name).open('xb') as f:f.write(raw)
          PY_SOURCE
          test -z "$(git status --short --untracked-files=all)"
          printf 'B12 DRAFT SELECTION LINUX INPUTS OK\\n' >&3
'''
 t=prefix+block+b+tail
 t=t.replace('E07 OBSERVED READINESS LINUX','B12 DRAFT SELECTION LINUX').replace('e07-readiness.','b12-selection.').replace('LocalInsightRequest.swift ObservedReadinessTests.swift -o readiness-test','DraftSelectionEvidence.swift DraftSelectionChecks.swift -o selection-test').replace('readiness-test','selection-test').replace('E07_OBSERVED_READINESS_ONLY_OK','B12_DRAFT_SELECTION_EVIDENCE_HOST_OK')
 need(t.count('DraftSelectionEvidence.swift DraftSelectionChecks.swift -o selection-test')==1 and 'LocalInsightRequest.swift' not in t and 'ObservedReadinessTests.swift' not in t and 'actions/upload-artifact' not in t and 'secrets.' not in t and 'workflow_dispatch' not in t and t.count('--depth=1024')==1,'exact two-source Linux-only scope')
 return t,PINS,values
def verify(parent,head):
 t,_,_=render(parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent,'exact direct child')
 need(git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'exact trigger/path')
 need(git('ls-tree',head,'--',NEW).startswith(b'100644 blob ') and blob(head,NEW)==t.encode(),'exact bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');x=p.parse_args()
 if x.verify_head:
  need(x.out is None,'one mode');verify(x.parent,x.verify_head);print('B12_LINUX_WORKFLOW_SCOPE_ONLY_OK')
 else:
  need(x.out is not None,'outside output');t,pins,values=render(x.parent);out=x.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve();need(out!=repo and repo not in out.parents,'outside checkout')
  dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
  with dest.open('x') as f:f.write(t)
  print('B12_LINUX',len(pins),max(values.values()),sha(t.encode()),MESSAGE)
