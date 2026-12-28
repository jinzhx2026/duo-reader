"""Dormant E01 imported note exact seven-input Linux Swift workflow from actual E07 template."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
ACTUAL='fb2853f07093c4e3b60ae055b18c6cc98fad3a3e';ACTUAL_TREE='6ddf18b657cdfc80fbf8d440326c02b9be00efe6';ACTUAL_PARENT='b94f67d1dd1492567ab0578d8101b008aa795b90'
OLD='.github/workflows/duo-e07-observed-readiness-linux-v1.yml';OLD_SHA='400de50e1417c88d2d36ed6bf2bcfc3f15307f155c855d025931fc3b73c2ee3d'
OLD_MESSAGE='Test exact E07 observed readiness with pure Swift Linux [duo-e07-observed-readiness-linux-v1]'
NEW='.github/workflows/duo-e01-imported-note-integrity-linux-v1.yml'
MESSAGE='Test exact E01 imported note integrity with pure Swift Linux [duo-e01-imported-note-integrity-linux-v1]'
DIR='ci/e01-imported-note-integrity-draft'
BASE='501711fd4e7cc3e5faba47dd95eec545b6d0fa96';BASE_TREE='a0110d536dc0d1f0996a8d90fbde86f366c18302'
FREEZE='33f9bff5b77ac5cd9db761cfde4c9de8b4317582';TREE='5960506dbd51f582f677b69c308256ce2191443b'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';FORMAL_TREE='bee549ee1df1ceaa7c6ca7d27088e8b2815ab907';DEPTH=1024
PACKAGES={
 DIR:FREEZE,
 'ci/e01-e06-personalshelf-integration-draft':'cf3206349d34e259220dfa3bb4ac1e086d347f37',
 'ci/a08-stale-quote-draft':'0eb934a6def710528b3f66f386f1ddb6cbea9725',
 'ci/a08-direct-entry-draft':'078d29d84bf12ff9511c70002a9b97445f40bdc9',
 'ci/e01-imported-admission-draft':'50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33',
 'ci/e06-chapter-snapshot-provenance-draft':'60809a1d722c8ac40fde4351e8fe1af5db111162',
 'ci/e01-imported-36-compile-draft':'4684cd2a7122c6645ff08d50972e7b9168a79f4e',
 'ci/e06-chapter-37-compile-draft':'75afccbcf3c34518a845a7911b86097cb147c7d1',
 'ci/e06-chapter-host-dependency-draft':'f37a9432078a6ac77e05f75cf5f9d5380f5e9a04',
}
HOST={
 'CuratedNoteQuote.swift':'793edc55a48b2046b77149bee1f6fda50e25cc028dd3ef18d6ae9c6cf4e4187e',
 'ImportedNoteSource.swift':'32a43444dbe802a0c50ee2126e8795b2edfadeb33b897ec2be8b25c8433b6d23',
 'ReadingRecord.swift':'2a1c4cde292da7151c4aa59972daf0c8760967d8a23a3cec36ed725ce43043a0',
 'ReadingWindow.swift':'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff',
 'ReaderLayout.swift':'66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06',
 'LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8',
 'ImportedNoteIntegrityChecks.swift':'d732d1898b8cdb685e56951274405a001cf36fd5c716dbac9e9f13cc3a58dd29',
}
COMMAND='-swift-version 5 -parse-as-library '+ ' '.join(HOST)+' -o imported-note-check'
MARKER='E01_IMPORTED_NOTE_PERSONAL_INTEGRITY_HOST_OK'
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
 raw=blob(ACTUAL,OLD);need(sha(raw)==OLD_SHA,'exact actual E07 workflow bytes')
 t=raw.decode()
 refs={FORMAL:FORMAL_TREE,BASE:BASE_TREE,FREEZE:TREE,ACTUAL:ACTUAL_TREE}
 for ref in set(PACKAGES.values())|set(re.findall(r'^          git merge-base --is-ancestor ([0-9a-f]{40}) HEAD$',t,re.M)):
  tree=git('rev-parse',ref+'^{tree}').decode().strip()
  need(ref not in refs or refs[ref]==tree,'exact historical tree')
  refs[ref]=tree
 values={}
 for r,tree in sorted(refs.items()):
  need(git('rev-parse',r+'^{tree}').decode().strip()==tree,'exact frozen tree')
  git('merge-base','--is-ancestor',r,parent);values[r]=int(git('rev-list','--count',r+'..'+parent))+1
 need(max(values.values())+8<DEPTH,'bounded depth1024 insufficient')
 need(not git('diff','--name-only',FORMAL,parent,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'unchanged formal source')
 need(git('show','-s','--format=%P',ACTUAL).decode().strip()==ACTUAL_PARENT and git('show','-s','--format=%B',ACTUAL).decode().rstrip('\n')==OLD_MESSAGE,'exact actual E07 trigger')
 pins={p:h for h,p in re.findall(r'^          ([0-9a-f]{64})  (.*)$',t,re.M)}
 need(len(pins)==157,'exact historical input count')
 for p,h in pins.items():need(sha(blob(ACTUAL,p))==sha(blob(FREEZE,p))==h,'unchanged historical source pin '+p)
 pins[OLD]=OLD_SHA
 for folder,ref in PACKAGES.items():
  rows=git('ls-tree','-r',ref,'--',folder)
  need(rows and rows==git('ls-tree','-r',FREEZE,'--',folder)==git('ls-tree','-r',parent,'--',folder),'exact package tree '+folder)
  for row in rows.decode().splitlines():
   mode,p=row.split('\t',1);need(mode.startswith('100644 blob '),'exact package file mode')
   h=sha(blob(ref,p));need(p not in pins or pins[p]==h,'exact overlap '+p);pins[p]=h
 for p in ('DuoReader/ReadingWindow.swift','DuoReader/ReaderLayout.swift','DuoReader/LibraryTexts.swift','DuoReader/ReadingRecord.swift','DuoReader/ReaderScreen.swift','DuoReader/ReadingNote.swift','DuoReader/PersonalShelf.swift'):
  h=sha(blob(FORMAL,p));need(p not in pins or pins[p]==h,'formal exact overlap '+p);pins[p]=h
 for p,h in pins.items():need(sha(blob(FREEZE,p))==sha(blob(parent,p))==h,'exact E01 input pin '+p)
 t=once(t,OLD,NEW,2);t=once(t,OLD_MESSAGE,MESSAGE,2);t=once(t,ACTUAL_PARENT,parent,2)
 t=once(t,'name: Exact E07 observed readiness pure Swift Linux','name: Exact E01 imported note integrity pure Swift Linux')
 # Replace only historical E07-specific source/ancestry block, retaining
 # the actual free Linux isolation/toolchain shell before and after.
 a='          git merge-base --is-ancestor 00ec7470f84fe617cc4ff4787e0ddf0b47e31405 HEAD\n';b='          phase=TOOLCHAIN\n'
 need(t.count(a)==t.count(b)==1,'exact actual source block')
 prefix,tail=t.split(a,1);prior,tail=tail.split(b,1)
 need("LocalInsightRequest.swift" in prior and "E07 OBSERVED READINESS LINUX INPUTS OK" in prior,'actual old source-only scope')
 block=''
 for r,tree in sorted(refs.items()):
  block+=f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{values[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{tree}"\n'
 block+='          git diff --quiet "$formal" HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 for p in ('ci','DuoReader','DuoReaderUITests','Config','Share','project.yml'):
  h=git('rev-parse',parent+':'+p).decode().strip()
  block+=f'          test "$(git rev-parse HEAD:{p})" = "{h}"\n'
 block+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+'          END\n          sha256sum -c ../inputs\n'
 for folder,ref in sorted(PACKAGES.items()):
  block+=f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {ref} -- {folder})\n          test -z "$(find {folder} -type l -print)"\n'
 block+=f"""          export TMPDIR="$tmp" PYTHONDONTWRITEBYTECODE=1
          source_marker="$(python3 -I -B {DIR}/check.py --repo "$PWD" --ref "$GITHUB_SHA" --out "$tmp/isolated" 3>&-)"
          test "$source_marker" = 'E01_IMPORTED_NOTE_INTEGRITY_SOURCE_ONLY_OK f5492beadb1227b20dc19a47a9a01c0342104a00cd22592903a85ffcae85af61'
          python3 -I -B - "$tmp/isolated" 3>&- <<'PY_SOURCE'
          import hashlib,pathlib,sys,stat
          out=pathlib.Path(sys.argv[1]).resolve()
          expected={HOST!r}
          if set(p.name for p in out.iterdir())!=set(expected):raise ValueError('host inventory')
          for name,h in expected.items():
              p=out/name;st=p.lstat()
              if p.resolve()!=p or not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('exact regular input')
              if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError('exact host bytes')
          PY_SOURCE
          test -z "$(git status --short --untracked-files=all)"
          printf 'E01 IMPORTED NOTE INTEGRITY LINUX INPUTS OK\\n' >&3
"""
 t=prefix+block+b+tail
 t=t.replace('E07 OBSERVED READINESS LINUX','E01 IMPORTED NOTE INTEGRITY LINUX').replace('e07-readiness.','e01-note-integrity.').replace('LocalInsightRequest.swift ObservedReadinessTests.swift -o readiness-test',COMMAND).replace('readiness-test','imported-note-check').replace('E07_OBSERVED_READINESS_ONLY_OK',MARKER)
 t=once(t,'test "$(find . -maxdepth 1 -type f | wc -l)" = 2','test "$(find . -maxdepth 1 -type f | wc -l)" = 7')
 need(t.count(COMMAND)==1 and 'E07_OBSERVED_READINESS_ONLY_OK' not in t and 'actions/upload-artifact' not in t and 'secrets.' not in t and 'workflow_dispatch' not in t and t.count('--depth=1024')==1,'exact seven-input Linux-only scope')
 return t,pins,values
def verify(parent,head):
 t,_,_=render(parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent,'exact direct child')
 need(git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'exact trigger/path')
 need(git('ls-tree',head,'--',NEW).startswith(b'100644 blob ') and blob(head,NEW)==t.encode(),'exact bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');x=p.parse_args()
 if x.verify_head:
  need(x.out is None,'one mode');verify(x.parent,x.verify_head);print('E01_IMPORTED_NOTE_LINUX_WORKFLOW_SCOPE_ONLY_OK')
 else:
  need(x.out is not None,'outside output');t,pins,values=render(x.parent);out=x.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve();need(out!=repo and repo not in out.parents,'outside checkout')
  dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
  with dest.open('x') as f:f.write(t)
  print('E01_IMPORTED_NOTE_LINUX',len(pins),max(values.values()),sha(t.encode()),MESSAGE)
