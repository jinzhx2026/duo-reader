"""Dormant exact D06 pure language presentation Linux workflow only."""
import argparse,hashlib,re,json,subprocess as sp,sys
from pathlib import Path
DIR='ci/d06-language-linux-draft';SOURCE='ci/d06-authorized-language-fallback-draft'
FREEZE='13b6a81b33cf5f7e89f939142011ea263746fb9d';TREE='054b70b83b3d41852bd7a3430c88b68e29911b2c'
TEMPLATE='.github/workflows/duo-c-speech-terminal-linux-v1.yml';TEMPLATE_REF='868bbd0fb6953d7d0f6082c42852d3095f02806c';TEMPLATE_TREE='599fbb0a2ccdf6da00e6e3256cd93860d43bfb9c';TEMPLATE_SHA='354f63eb283ddb851d3e4a027a7174e727f7a165787586a81aa1fb2b39a09f83'
OLD_PARENT='fcffc9edb6e552964497879548e86b73e5764ab3';OLD_MESSAGE='Test exact C speech terminal identity on Linux [duo-c-speech-terminal-linux-v1]'
NEW='.github/workflows/duo-d06-authorized-language-linux-v1.yml';MESSAGE='Test exact D06 authorized language presentation on Linux [duo-d06-authorized-language-linux-v1]'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';OLDEST='de2f9c57f752ec1bc0b961b2becc6a8107b866e5';FORMAL_PATHS=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DEPTH=1024;RESERVE=8;FILES=('README.md','generate.py','test_wiring.py')
SOURCE_FILES=('README.md','LanguageProjectionChecks.swift','language-current-fix.patch','test_source.py')
EXTRA_FREEZES={'e820d9648e14fcdc6cd0799c03b3daca6e1c0723':'fba21739ba9c7da4d7961076cc00dd7c02429398'}
RULES='e5b20bdeedf149f179cc914823b9e82bbb342a69a10134c731cd79374f676ebb';FIXTURE='96d740605db24ec4aee0b76564bc5a0e2f40e36197010e84b8ab8278c7f9f3bd'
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
 need(int(git(repo,'rev-list','--count',OLDEST+'..'+FREEZE))==768,'exact known oldest history')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_PATHS),'formal product drift')
 raw=blob(repo,TEMPLATE_REF,TEMPLATE);need(sha(raw)==TEMPLATE_SHA and blob(repo,parent,TEMPLATE)==raw,'exact successful C Linux template')
 text=raw.decode();pins={}
 for h,p in re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',text,re.M):
  need(p not in pins and sha(blob(repo,TEMPLATE_REF,p))==sha(blob(repo,parent,p))==h,'exact prior dependency '+p);pins[p]=h
 need(len(pins)==280,'exact preceding280 pins');pins[TEMPLATE]=TEMPLATE_SHA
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
 need(len(pins)==288,'exact288 total pins')
 oldcounts={r:int(n) for r,n in re.findall(r'^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',text,re.M)}
 need(OLDEST in oldcounts and FORMAL in oldcounts,'exact prior ancestry')
 trees=dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',text,re.M))
 for r,n in oldcounts.items():need(int(git(repo,'rev-list','--count',r+'..'+TEMPLATE_REF))==n,'exact actual prior count')
 trees.update({FREEZE:TREE,TEMPLATE_REF:TEMPLATE_TREE,**EXTRA_FREEZES});counts={}
 for r in sorted(set(oldcounts)|set(trees)):
  git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 for r,t in trees.items():freeze(repo,r,t,parent)
 need(len(counts)==73,'exact73 ancestry');reserve(counts)
 text=once(text,TEMPLATE,NEW,2);text=once(text,OLD_MESSAGE,MESSAGE,2);text=once(text,OLD_PARENT,parent,2)
 text=once(text,'name: Exact C speech terminal pure Swift Linux','name: Exact D06 authorized language pure Swift Linux')
 text=text.replace('C SPEECH TERMINAL LINUX','D06 AUTHORIZED LANGUAGE LINUX').replace('c-terminal.XXXXXXXX','d06-lang.XXXXXXXX')
 start=text.index('          git merge-base --is-ancestor ');end=text.index("          printf 'D06 AUTHORIZED LANGUAGE LINUX INPUTS OK",start)
 body=''.join(f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n}"\n' for r,n in sorted(counts.items()))+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in sorted(trees.items()))
 body+='          git diff --quiet "$formal" HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 for p in ('ci',*FORMAL_PATHS):body+=f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n'
 body+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+"          END\n          sha256sum -c ../inputs\n"
 for folder in packages:body+=f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {FREEZE} -- {folder})\n'
 body+=f'''          test -z "$(find {SOURCE} {DIR} -type l -print)"
          export TMPDIR="$tmp" PYTHONDONTWRITEBYTECODE=1
          python3 -B {SOURCE}/test_source.py "$PWD" -v 3>&-
          python3 -I -B {SOURCE}/test_source.py "$PWD" --extract "$tmp/isolated" 3>&-
          printf '%s  %s\\n' '{RULES}' "$tmp/isolated/RegionRules.swift" | sha256sum -c -
          printf '%s  %s\\n' '{FIXTURE}' "{SOURCE}/LanguageProjectionChecks.swift" | sha256sum -c -
          cp {SOURCE}/LanguageProjectionChecks.swift "$tmp/isolated/LanguageProjectionChecks.swift"
          test -z "$(git status --short --untracked-files=all)"
'''
 text=text[:start]+body+text[end:]
 text=once(text,'-swift-version 5 -parse-as-library LampSpeechTerminal.swift SpeechTerminalChecks.swift -o terminal-test','-swift-version 5 -parse-as-library RegionRules.swift LanguageProjectionChecks.swift -o language-test')
 text=once(text,'test -x terminal-test','test -x language-test');text=once(text,'./terminal-test','./language-test');text=once(text,'C_SPEECH_TERMINAL_IDENTITY_HOST_OK','D06_CURRENT_AUTHORIZATION_LANGUAGE_PRESENTATION_OK')
 need(text.count('swiftc')==1 and 'actions/' not in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'one pure host')
 return text,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact single workflow')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('D06_LANGUAGE_LINUX_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
