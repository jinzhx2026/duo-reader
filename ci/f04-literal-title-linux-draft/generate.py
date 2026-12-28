"""Dormant exact F04 title identity host Linux workflow only."""
import argparse,hashlib,re,json,subprocess as sp,sys
from pathlib import Path
DIR='ci/f04-literal-title-linux-draft';SOURCE='ci/f04-literal-title-draft';ASSEMBLY='ci/f04-selected37-source-draft'
FREEZE='c6157995483973b0a9ea2aa36ca1c4e1643e9cb4';TREE='eaed4f21f1bd2c609da32e85248d32bc2e415e45'
TEMPLATE='.github/workflows/duo-f05-sibling-title-linux-v1.yml';TEMPLATE_REF='c4bd3cedcb1415eb394066edd71bcbba2d9ba100';TEMPLATE_TREE='cf265d51c9e6b14e0b5bb2902e3b4674b8830e68';TEMPLATE_SHA='cede1cee231599ac8fc61e74772a10c67699b76226936cfcb850df86636a8ad7'
OLD_PARENT='b31bd36cf1a64e87e3eab7d876c73055c413c59e';OLD_MESSAGE='Test exact F05 same-key sibling title guard on Linux [duo-f05-sibling-title-linux-v1]'
NEW='.github/workflows/duo-f04-literal-title-linux-v1.yml';MESSAGE='Test exact F04 literal title citation identity on Linux [duo-f04-literal-title-linux-v1]'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';OLDEST='de2f9c57f752ec1bc0b961b2becc6a8107b866e5';FORMAL_PATHS=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DEPTH=1024;RESERVE=8;FILES=('README.md','generate.py','test_wiring.py')
SOURCE_FILES=('README.md','LiteralTitleTests.swift','check.py','literal-title.patch','test_source.py')
EXTRA_FREEZES={'f558061531d313fc4d68609f8481af46d045246b':'ef7ec9e056a950d3ef2fc667c936f489d4457d5b','c405f47cfaefef30e0d9844ee43aa9f2d3b777d6':'51dfa47f7e894a5436c84e295e101b72bb57a55a','79523b11180041ffaadcdb7b52a444a700226812':'f3977b8ff6d90bd003c10eab9f5b573137f721b7','253b0de32e9d11f6e00ccf28189ec6c2265b56e1':'276b249404501392a2403db4516152da352b2534'}
SELECTED='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml';SELECTED_REF='79523b11180041ffaadcdb7b52a444a700226812';SELECTED_SHA='edfead0d5c03c4d7d06bc2d9f2efc7b3b894a03c66fd23153815702957f9fc8a'
APPLE='.github/workflows/duo-f04-extracted-live-citation-host-depth1024-v2.yml';APPLE_REF='253b0de32e9d11f6e00ccf28189ec6c2265b56e1';APPLE_SHA='1f943a3befd096a7b30e421379d68892f0741b9a669ec905e6e10c21c13f164b'
HOST={'CitationIdentity.swift':'9000fd1ff349bf206ed5d3189be069d758f4af751f82dcffbda64ef295e29eb9','CitationDecision.swift':'da667b04d8ae415db663f0d3754b86828cfa95e5c3d2d9e865c18f4889afc2a3','AtlasDisplayAction.swift':'147d5468e1ce1b9ac1a351c5ff126569d9eac2c04e55e293a2b37a7d9bec337b'}
FIXTURE_SHA='3a5d1c8dd8350edfa7cbc72b0eabee10e4f688f3ce706674d15ec9fe4f93705e'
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
 need(int(git(repo,'rev-list','--count',OLDEST+'..'+FREEZE))==754,'exact known oldest history')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_PATHS),'formal product drift')
 raw=blob(repo,TEMPLATE_REF,TEMPLATE);need(sha(raw)==TEMPLATE_SHA and blob(repo,parent,TEMPLATE)==raw,'exact successful F05 Linux template')
 text=raw.decode();pins={}
 for h,p in re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',text,re.M):
  need(p not in pins and sha(blob(repo,TEMPLATE_REF,p))==sha(blob(repo,parent,p))==h,'exact prior dependency '+p);pins[p]=h
 need(len(pins)==183,'exact prior183 source pins');pins[TEMPLATE]=TEMPLATE_SHA
 selected=blob(repo,SELECTED_REF,SELECTED);need(sha(selected)==SELECTED_SHA and selected==blob(repo,parent,SELECTED),'exact selected36 actual dependencies')
 apples=blob(repo,APPLE_REF,APPLE);need(sha(apples)==APPLE_SHA and apples==blob(repo,parent,APPLE),'exact historical Apple host template');pins[SELECTED]=SELECTED_SHA;pins[APPLE]=APPLE_SHA
 priorpins=re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',selected.decode(),re.M);need(len(priorpins)==194,'exact selected36 actual194 pins')
 for h,p in priorpins:
  need(pins.get(p,h)==h and sha(blob(repo,SELECTED_REF,p))==sha(blob(repo,parent,p))==h,'exact selected36 dependency '+p);pins[p]=h
 packages=(SOURCE,ASSEMBLY,'ci/f04-live-citation-host-draft','ci/f04-live-citation-recheck-draft')
 for folder in packages:
  need(row(repo,parent,folder)==row(repo,FREEZE,folder),'exact frozen package tree '+folder)
  names=git(repo,'ls-tree','-r','--name-only',FREEZE,'--',folder).decode().splitlines()
  if folder==SOURCE:need(set(names)=={SOURCE+'/'+n for n in SOURCE_FILES},'exact five-file candidate')
  for p in names:
   h=sha(blob(repo,FREEZE,p));need(pins.get(p,h)==h and sha(blob(repo,parent,p))==h,'exact package pin '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact own bytes');pins[p]=sha(b)
 need(len(pins)==271,'exact271 total pins')
 oldcounts={r:int(n) for r,n in re.findall(r'^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',text,re.M)}
 need(OLDEST in oldcounts and FORMAL in oldcounts,'exact prior ancestry')
 trees=dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',text,re.M))
 for r,n in oldcounts.items():need(int(git(repo,'rev-list','--count',r+'..'+TEMPLATE_REF))==n,'exact actual prior count')
 othercounts={r:int(n) for r,n in re.findall(r'^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',selected.decode(),re.M)}
 need(len(othercounts)==50,'exact selected36 ancestry')
 for r,n in othercounts.items():need(int(git(repo,'rev-list','--count',r+'..'+SELECTED_REF))==n,'exact selected36 historical count')
 trees.update(dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',selected.decode(),re.M)))
 trees.update({FREEZE:TREE,TEMPLATE_REF:TEMPLATE_TREE,**EXTRA_FREEZES});counts={}
 for r in sorted(set(oldcounts)|set(othercounts)|set(trees)):
  git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 for r,t in trees.items():freeze(repo,r,t,parent)
 need(len(counts)==67,'exact67 ancestry');reserve(counts)
 text=once(text,TEMPLATE,NEW,2);text=once(text,OLD_MESSAGE,MESSAGE,2);text=once(text,OLD_PARENT,parent,2)
 text=once(text,'name: Exact F05 same-key sibling title pure Swift Linux','name: Exact F04 literal citation title pure Swift Linux')
 text=text.replace('F05 SIBLING TITLE LINUX','F04 TITLE IDENTITY LINUX').replace('f05-sibling.XXXXXXXX','f04-title.XXXXXXXX')
 start=text.index('          git merge-base --is-ancestor ');end=text.index("          printf 'F04 TITLE IDENTITY LINUX INPUTS OK",start)
 body=''.join(f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n}"\n' for r,n in sorted(counts.items()))+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in sorted(trees.items()))
 body+='          git diff --quiet "$formal" HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 for p in ('ci',*FORMAL_PATHS):body+=f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n'
 body+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+"          END\n          sha256sum -c ../inputs\n"
 for folder in packages:body+=f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {FREEZE} -- {folder})\n'
 body+=f'''          test -z "$(find {SOURCE} {DIR} {ASSEMBLY} -type l -print)"
          mkdir "$tmp/isolated"
          export TMPDIR="$tmp" PYTHONDONTWRITEBYTECODE=1
          python3 -B {SOURCE}/test_source.py "$PWD" -q 3>&-
          python3 -I -B - "$GITHUB_SHA" "$tmp/isolated" 3>&- <<'PY_SOURCE'
          import importlib.util, pathlib, sys, hashlib
          root=pathlib.Path.cwd().resolve()
          out=pathlib.Path(sys.argv[2]).resolve()
          spec=importlib.util.spec_from_file_location('exact_literal_title',root/'{SOURCE}/check.py')
          m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
          final,host,fixture,fullmap=m.load(root)
          if fullmap!='8af3b66cb1ac4497d354f6dfaad99a2962dad9cea00eb9e47f29220e5f42ec1a':raise ValueError('exact full map')
          expected={HOST!r}
          if set(host)!=set(expected):raise ValueError('exact three extracted declaration files')
          for name,raw in host.items():
              if hashlib.sha256(raw).hexdigest()!=expected[name]:raise ValueError('exact derived source')
              with (out/pathlib.Path(name).name).open('xb') as f:f.write(raw)
          if hashlib.sha256(fixture).hexdigest()!='{FIXTURE_SHA}':raise ValueError('exact new fixture')
          with (out/'LiteralTitleTests.swift').open('xb') as f:f.write(fixture)
          PY_SOURCE
          test -z "$(git status --short --untracked-files=all)"
'''
 text=text[:start]+body+text[end:]
 text=once(text,'test "$(find . -maxdepth 1 -type f | wc -l)" = 7','test "$(find . -maxdepth 1 -type f | wc -l)" = 4')
 oldcmd='-swift-version 5 -parse-as-library AtlasTopicSourceRoute.swift KnowledgeMap.swift LibraryTexts.swift ReadingRecord.swift ReadingWindow.swift ReaderLayout.swift SiblingTitleTests.swift -o sibling-test'
 text=once(text,oldcmd,'-swift-version 5 -parse-as-library '+ ' '.join(HOST)+' LiteralTitleTests.swift -o literal-test')
 text=once(text,'test -x sibling-test','test -x literal-test');text=once(text,'./sibling-test','./literal-test');text=once(text,'F05_SAME_KEY_SIBLING_TITLE_ONLY_OK','F04_LITERAL_TITLE_IDENTITY_ONLY_OK')
 need(text.count('swiftc')==1 and 'actions/' not in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'one pure host')
 return text,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact single workflow')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F04_LITERAL_TITLE_LINUX_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
