"""Dormant exact F05 sibling host Linux workflow only."""
import argparse,hashlib,re,json,subprocess as sp,sys
from pathlib import Path
DIR='ci/f05-sibling-title-linux-draft';SOURCE='ci/f05-sibling-title-draft';COMPOSE='ci/e05-f05-composition-draft'
FREEZE='35f00c397971bb9333ddaac4f35d5c1afbcabdbf';TREE='01a2e973bfb38ad47f3f4c96f5b9899db83787ca'
TEMPLATE='.github/workflows/duo-e07-observed-readiness-linux-v1.yml';TEMPLATE_REF='fb2853f07093c4e3b60ae055b18c6cc98fad3a3e';TEMPLATE_TREE='6ddf18b657cdfc80fbf8d440326c02b9be00efe6';TEMPLATE_SHA='400de50e1417c88d2d36ed6bf2bcfc3f15307f155c855d025931fc3b73c2ee3d'
OLD_PARENT='b94f67d1dd1492567ab0578d8101b008aa795b90';OLD_MESSAGE='Test exact E07 observed readiness with pure Swift Linux [duo-e07-observed-readiness-linux-v1]'
NEW='.github/workflows/duo-f05-sibling-title-linux-v1.yml';MESSAGE='Test exact F05 same-key sibling title guard on Linux [duo-f05-sibling-title-linux-v1]'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';OLDEST='de2f9c57f752ec1bc0b961b2becc6a8107b866e5';FORMAL_PATHS=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DEPTH=1024;RESERVE=8;FILES=('README.md','generate.py','test_wiring.py')
SOURCE_FILES=('README.md','SiblingTitleTests.swift','check.py','same-key-title.patch','test_source.py')
EXTRA_FREEZES={'9347fc952829bc1a414d209da03b7a67b6cb7435':'13560ec1748ad806d40bc9d1061ea66d18d8e7f1','1681d9a7f96f2140b8087506990a01962f809b47':'7e715d25ae60f943b692efad0fc02ee70b225624','dde3f7abe621ec000d00b658308b454fcd2f3a6f':'bd5bb5ea9261a3960ae1bdec89ac21848010ff5e','078d29d84bf12ff9511c70002a9b97445f40bdc9':'5b63ef15bb3cc5f2c0db96dd075bf59ef0534551'}
HOST={'DuoReader/AtlasTopicSourceRoute.swift':'0a5e0ebfb5c8f9edd4057a8ac9d2924691f4360ce1868f59bdb8962210fa2fd9','DuoReader/KnowledgeMap.swift':'a367928a70caa9e784328fa302755cb6ebece24db638b4b0ae6cb46af9dce9ed','DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8','DuoReader/ReadingRecord.swift':'fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6','DuoReader/ReadingWindow.swift':'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff','DuoReader/ReaderLayout.swift':'66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06'}
FIXTURE_SHA='1242767ce80302b60c6dd84036505542955514913624717a8ee14e83dbf64ab9'
def need(a,b):
 if not a:raise ValueError(b)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,n):return git(repo,'ls-tree','-z',ref,'--',n)
def blob(repo,ref,n):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(n.encode())+rb'\0',row(repo,ref,n)),'exact regular source '+n);return git(repo,'show',ref+':'+n)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def freeze(repo,ref,tree,parent):
 need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact tree');git(repo,'merge-base','--is-ancestor',ref,parent)
def reserve(counts):need(max(counts.values())+RESERVE<DEPTH,'strict depth reserve')
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent,'exact parent')
 need(not row(repo,parent,NEW),'new workflow exists')
 for r,t in {FREEZE:TREE,TEMPLATE_REF:TEMPLATE_TREE,**EXTRA_FREEZES}.items():freeze(repo,r,t,parent)
 need(int(git(repo,'rev-list','--count',OLDEST+'..'+FREEZE))==732,'exact known oldest history')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_PATHS),'formal product drift')
 raw=blob(repo,TEMPLATE_REF,TEMPLATE);need(sha(raw)==TEMPLATE_SHA and blob(repo,parent,TEMPLATE)==raw,'exact successful E07 Linux template')
 text=raw.decode();pins={}
 for h,p in re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',text,re.M):
  need(p not in pins and sha(blob(repo,TEMPLATE_REF,p))==sha(blob(repo,parent,p))==h,'exact prior dependency '+p);pins[p]=h
 need(len(pins)==157,'exact prior157 source pins');pins[TEMPLATE]=TEMPLATE_SHA
 packages=(SOURCE,COMPOSE,'ci/e05-scope-caption-draft','ci/f05-direct-topic-source-draft')
 for folder in packages:
  need(row(repo,parent,folder)==row(repo,FREEZE,folder),'exact frozen package tree '+folder)
  names=git(repo,'ls-tree','-r','--name-only',FREEZE,'--',folder).decode().splitlines()
  if folder==SOURCE:need(set(names)=={SOURCE+'/'+n for n in SOURCE_FILES},'exact five-file candidate')
  for p in names:
   h=sha(blob(repo,FREEZE,p));need(pins.get(p,h)==h and sha(blob(repo,parent,p))==h,'exact package pin '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact own bytes');pins[p]=sha(b)
 need(len(pins)==183,'exact 183 total pins')
 oldcounts={r:int(n) for r,n in re.findall(r'^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',text,re.M)}
 need(OLDEST in oldcounts and FORMAL in oldcounts,'exact prior ancestry')
 trees=dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',text,re.M))
 for r,n in oldcounts.items():need(int(git(repo,'rev-list','--count',r+'..'+TEMPLATE_REF))==n,'exact actual prior count')
 trees.update({FREEZE:TREE,TEMPLATE_REF:TEMPLATE_TREE,**EXTRA_FREEZES});counts={}
 for r in sorted(set(oldcounts)|set(trees)):
  git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 for r,t in trees.items():freeze(repo,r,t,parent)
 reserve(counts)
 text=once(text,TEMPLATE,NEW,2);text=once(text,OLD_MESSAGE,MESSAGE,2);text=once(text,OLD_PARENT,parent,2)
 text=once(text,'name: Exact E07 observed readiness pure Swift Linux','name: Exact F05 same-key sibling title pure Swift Linux')
 text=text.replace('E07 OBSERVED READINESS LINUX','F05 SIBLING TITLE LINUX').replace('e07-readiness.XXXXXXXX','f05-sibling.XXXXXXXX')
 start=text.index('          git merge-base --is-ancestor ');end=text.index("          printf 'F05 SIBLING TITLE LINUX INPUTS OK",start)
 body=''.join(f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n}"\n' for r,n in sorted(counts.items()))+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in sorted(trees.items()))
 body+='          git diff --quiet "$formal" HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 for p in ('ci',*FORMAL_PATHS):body+=f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n'
 body+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+"          END\n          sha256sum -c ../inputs\n"
 for folder in packages:body+=f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {FREEZE} -- {folder})\n'
 body+=f'''          test -z "$(find {SOURCE} {DIR} {COMPOSE} -type l -print)"
          mkdir "$tmp/isolated"
          export TMPDIR="$tmp" PYTHONDONTWRITEBYTECODE=1
          python3 -B {SOURCE}/test_source.py "$PWD" -q 3>&-
          python3 -I -B - "$GITHUB_SHA" "$tmp/isolated" 3>&- <<'PY_SOURCE'
          import importlib.util, pathlib, sys, hashlib
          root=pathlib.Path.cwd().resolve()
          out=pathlib.Path(sys.argv[2]).resolve()
          spec=importlib.util.spec_from_file_location('exact_sibling',root/'{SOURCE}/check.py')
          m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
          final,host,fixture=m.load(root,sys.argv[1])
          expected={HOST!r}
          if set(host)!=set(expected):raise ValueError('exact six-file closure')
          for name,raw in host.items():
              if hashlib.sha256(raw).hexdigest()!=expected[name]:raise ValueError('exact derived source')
              with (out/pathlib.Path(name).name).open('xb') as f:f.write(raw)
          if hashlib.sha256(fixture).hexdigest()!='{FIXTURE_SHA}':raise ValueError('exact new fixture')
          with (out/'SiblingTitleTests.swift').open('xb') as f:f.write(fixture)
          PY_SOURCE
          test -z "$(git status --short --untracked-files=all)"
'''
 text=text[:start]+body+text[end:]
 text=once(text,'test "$(find . -maxdepth 1 -type f | wc -l)" = 2','test "$(find . -maxdepth 1 -type f | wc -l)" = 7')
 text=once(text,'LocalInsightRequest.swift ObservedReadinessTests.swift -o readiness-test','-swift-version 5 -parse-as-library '+ ' '.join(Path(n).name for n in HOST)+' SiblingTitleTests.swift -o sibling-test')
 text=once(text,'test -x readiness-test','test -x sibling-test');text=once(text,'./readiness-test','./sibling-test');text=once(text,'E07_OBSERVED_READINESS_ONLY_OK','F05_SAME_KEY_SIBLING_TITLE_ONLY_OK')
 need(text.count('swiftc')==1 and 'actions/' not in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'one pure host')
 return text,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact single workflow')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F05_SIBLING_LINUX_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
