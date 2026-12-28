"""Dormant exact F04 title identity host Linux workflow only."""
import argparse,hashlib,re,json,subprocess as sp,sys
from pathlib import Path
DIR='ci/c-speech-terminal-linux-draft';SOURCE='ci/c-speech-cancel-terminal-draft'
FREEZE='ce0d36ac7a5403e665611863639d7caf92d18bfb';TREE='985f00b0fd6312e9878355fc613ecc0fa42134bd'
TEMPLATE='.github/workflows/duo-f04-literal-title-linux-v1.yml';TEMPLATE_REF='cc17ea60e127a8e0334a6c2801d0da0b671c99df';TEMPLATE_TREE='bcfc65785f1541d151c29738cc8776e648c56c95';TEMPLATE_SHA='e8b1c58c450eb2910487114cfef78ec7c170f6764a6b45b72fa4454c07893277'
OLD_PARENT='2de32eee66613bbbb417764d7de069ef62c93b87';OLD_MESSAGE='Test exact F04 literal title citation identity on Linux [duo-f04-literal-title-linux-v1]'
NEW='.github/workflows/duo-c-speech-terminal-linux-v1.yml';MESSAGE='Test exact C speech terminal identity on Linux [duo-c-speech-terminal-linux-v1]'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';OLDEST='de2f9c57f752ec1bc0b961b2becc6a8107b866e5';FORMAL_PATHS=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DEPTH=1024;RESERVE=8;FILES=('README.md','generate.py','prepare.py','test_wiring.py')
SOURCE_FILES=('README.md','SpeechTerminalChecks.swift','speech-cancel-terminal.patch','test_source.py')
EXTRA_FREEZES={'73984dbb402becaf523ff985652e9143aceeb116':'e5514fe142f1305af07a8b84dc9686868b4b9f1e','78e94919ff2500b96f36e271248faf99b0763621':'6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'}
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
 need(int(git(repo,'rev-list','--count',OLDEST+'..'+FREEZE))==760,'exact known oldest history')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_PATHS),'formal product drift')
 raw=blob(repo,TEMPLATE_REF,TEMPLATE);need(sha(raw)==TEMPLATE_SHA and blob(repo,parent,TEMPLATE)==raw,'exact successful F05 Linux template')
 text=raw.decode();pins={}
 for h,p in re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',text,re.M):
  need(p not in pins and sha(blob(repo,TEMPLATE_REF,p))==sha(blob(repo,parent,p))==h,'exact prior dependency '+p);pins[p]=h
 need(len(pins)==271,'exact preceding271 pins');pins[TEMPLATE]=TEMPLATE_SHA
 packages=(SOURCE,)
 for folder in packages:
  need(row(repo,parent,folder)==row(repo,FREEZE,folder),'exact frozen package tree '+folder)
  names=git(repo,'ls-tree','-r','--name-only',FREEZE,'--',folder).decode().splitlines()
  if folder==SOURCE:need(set(names)=={SOURCE+'/'+n for n in SOURCE_FILES},'exact four-file candidate')
  for p in names:
   h=sha(blob(repo,FREEZE,p));need(pins.get(p,h)==h and sha(blob(repo,parent,p))==h,'exact package pin '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact own bytes');pins[p]=sha(b)
 need(len(pins)==280,'exact280 total pins')
 oldcounts={r:int(n) for r,n in re.findall(r'^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',text,re.M)}
 need(OLDEST in oldcounts and FORMAL in oldcounts,'exact prior ancestry')
 trees=dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',text,re.M))
 for r,n in oldcounts.items():need(int(git(repo,'rev-list','--count',r+'..'+TEMPLATE_REF))==n,'exact actual prior count')
 trees.update({FREEZE:TREE,TEMPLATE_REF:TEMPLATE_TREE,**EXTRA_FREEZES});counts={}
 for r in sorted(set(oldcounts)|set(trees)):
  git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 for r,t in trees.items():freeze(repo,r,t,parent)
 need(len(counts)==70,'exact70 ancestry');reserve(counts)
 text=once(text,TEMPLATE,NEW,2);text=once(text,OLD_MESSAGE,MESSAGE,2);text=once(text,OLD_PARENT,parent,2)
 text=once(text,'name: Exact F04 literal citation title pure Swift Linux','name: Exact C speech terminal pure Swift Linux')
 text=text.replace('F04 TITLE IDENTITY LINUX','C SPEECH TERMINAL LINUX').replace('f04-title.XXXXXXXX','c-terminal.XXXXXXXX')
 start=text.index('          git merge-base --is-ancestor ');end=text.index("          printf 'C SPEECH TERMINAL LINUX INPUTS OK",start)
 body=''.join(f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n}"\n' for r,n in sorted(counts.items()))+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in sorted(trees.items()))
 body+='          git diff --quiet "$formal" HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 for p in ('ci',*FORMAL_PATHS):body+=f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n'
 body+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+"          END\n          sha256sum -c ../inputs\n"
 for folder in packages:body+=f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {FREEZE} -- {folder})\n'
 body+=f'''          test -z "$(find {SOURCE} {DIR} -type l -print)"
          mkdir "$tmp/isolated"
          export TMPDIR="$tmp" PYTHONDONTWRITEBYTECODE=1
          python3 -I -B {DIR}/prepare.py --repo "$PWD" --ref "$GITHUB_SHA" --out "$tmp/isolated" 3>&-
          test -z "$(git status --short --untracked-files=all)"
'''
 text=text[:start]+body+text[end:]
 text=once(text,'test "$(find . -maxdepth 1 -type f | wc -l)" = 4','test "$(find . -maxdepth 1 -type f | wc -l)" = 2')
 text=once(text,'-swift-version 5 -parse-as-library CitationIdentity.swift CitationDecision.swift AtlasDisplayAction.swift LiteralTitleTests.swift -o literal-test','-swift-version 5 -parse-as-library LampSpeechTerminal.swift SpeechTerminalChecks.swift -o terminal-test')
 text=once(text,'test -x literal-test','test -x terminal-test');text=once(text,'./literal-test','./terminal-test');text=once(text,'F04_LITERAL_TITLE_IDENTITY_ONLY_OK','C_SPEECH_TERMINAL_IDENTITY_HOST_OK')
 need(text.count('swiftc')==1 and 'actions/' not in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'one pure host')
 return text,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact single workflow')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('C_SPEECH_TERMINAL_LINUX_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
