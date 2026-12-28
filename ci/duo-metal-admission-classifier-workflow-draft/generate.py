"""Dormant exact independent no-sign/no-upload Metal admission renderer."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
ACT='c90d11ea9df44dcf1dffcd37a110ec27944e5f01';ACT_TREE='9579655c595c574aa3fb9970f8937ba0dc4a9cae'
PREV='0c8b1c0c9b1256827abe4c912174092827e8c69c';PREV_TREE='1d8e62e27a7cb9bcd4c77dc31175e7db29cfc8f1'
OLD='.github/workflows/duo-p0-metal-simulator-compiler-admission-v2.yml';OLD_SHA='5fb5da224d6be66f0931b6045d11c4527d6968d7032fe58f4454f4c492321263'
OTHER='.github/workflows/duo-docx-formal-sdk-typecheck-v4.yml'
OLD_MESSAGE='Reapply both Duo Metal and DOCX compiler Mac prechecks after zero-step cancellation [duo-two-standard-mac-prechecks-v2]'
FREEZE='75dedaf7fb264d239788de336b8b3fc9b672d5ec';TREE='6ac7cb3fb37283207592adb534387f372e6b7930'
SOURCE='ci/duo-metal-admission-classifier-draft';DIR='ci/duo-metal-admission-classifier-workflow-draft'
FILES=('README.md','generate.py','test_generate.py')
PINS={'README.md':'fcfa6d3100d5720fdf91cc62cfae7705107d840eafc2f3288bcf94e2ac2f20a1','classifier.py':'331ef70548b3011946689f5467262216a24dabd9f993770cae98c054bbc1d20b','test_classifier.py':'201d4e602c80138c44a8cc9569e8d074e04d22bb7b29dcbfbee2d6b7eb0b9473'}
NEW='.github/workflows/duo-metal-simulator-admission-classifier-v3.yml'
MESSAGE='Classify actual exact Metal compiler admission without signing or upload [duo-metal-simulator-admission-classifier-v3]'
BASE='de2f9c57f752ec1bc0b961b2becc6a8107b866e5';BASE_TREE='2e43fb72cfad9054cfe19472422d89a4657184e4'
FORMAL=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def sha(x):return hashlib.sha256(x).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree','-z',ref,'--',p)
def blob(repo,ref,p):
 need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row(repo,ref,p)),'exact regular blob')
 return git(repo,'show',ref+':'+p)
def exact_folder(repo,parent,folder,names,ref=None):
 paths=git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines()
 need(set(paths)=={folder+'/'+n for n in names},'exact package inventory')
 if ref:need(row(repo,parent,folder)==row(repo,ref,folder),'exact frozen package')
 return {p:sha(blob(repo,parent,p)) for p in paths}
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact owner template anchor');return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'new unique path, exact old')
 for r,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(BASE,BASE_TREE),(FREEZE,TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact source tree');git(repo,'merge-base','--is-ancestor',r,parent)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().splitlines()==['A\t'+OTHER,'A\t'+OLD],'exact prior two-path actual activation')
 need(not git(repo,'diff','--name-only',ACT,parent,'--',*FORMAL),'unchanged formal tree')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and blob(repo,parent,OLD)==raw,'exact old workflow')
 pins=exact_folder(repo,parent,SOURCE,PINS,FREEZE);need(pins=={SOURCE+'/'+n:h for n,h in PINS.items()},'exact classifier source')
 own=exact_folder(repo,parent,DIR,FILES);need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact renderer')
 pins.update(own);pins[OLD]=OLD_SHA
 chain=git(repo,'rev-list','--first-parent','--max-count=1023',parent).decode().splitlines();counts={}
 for ref in (ACT,PREV,BASE,FREEZE):
  need(ref in chain,'bounded ancestor missing');counts[ref]=chain.index(ref)+1;need(counts[ref]+8<1024,'bounded1024 reserve exhausted')
 need(max(counts.values())+8>=512,'1024 required')
 helper=types.ModuleType('exact_dormant_classifier')
 exec(compile(blob(repo,parent,SOURCE+'/classifier.py'),SOURCE+'/classifier.py','exec'),helper.__dict__)
 derived=helper.derive_python(raw)
 # Explicit exact helper binding only; no alternate process, installer or signing.
 derived=once(derived,'import os, pathlib, platform, re, subprocess, sys, time\n','import os, pathlib, platform, re, subprocess, sys, time\nfrom runpy import run_path\ndiagnose = run_path(sys.argv[1])["diagnose"]\n')
 text=raw.decode();begin="          python3 -I -B - >&4 <<'PY'\n";end='\n          PY\n'
 head,tail=text.split(begin,1);_,tail=tail.split(end,1)
 head=once(head,'name: Duo 27.3 Metal compiler admission','name: Duo 27.3 Metal compiler admission classifier',1)
 head=once(head,'permissions:\n  contents: read\n','permissions: {}\n')
 head=once(head,'          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1\n','          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1\n          unset GH_TOKEN GITHUB_TOKEN ACTIONS_RUNTIME_TOKEN GITHUB_ENV GITHUB_OUTPUT GITHUB_STEP_SUMMARY\n')
 head=once(head,PREV,parent,2);head=once(head,PREV_TREE,git(repo,'rev-parse',parent+'^{tree}').decode().strip())
 head=once(head,OLD_MESSAGE,MESSAGE,2)
 olddiff="          test \"$(git diff --no-renames --name-status HEAD^ HEAD)\" = \"$(printf 'A\\t%s\\n' '"+OTHER+"' '"+OLD+"')\"\n"
 newdiff="          test \"$(git diff --no-renames --name-status HEAD^ HEAD)\" = \"$(printf 'A\\t%s\\n' '"+NEW+"')\"\n"
 head=once(head,olddiff,newdiff);head=once(head,OLD,NEW,2)
 guard=''.join(f'          test "$(git rev-parse --verify HEAD~{counts[r]})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r in counts)
 guard+=''.join(f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",ACT+":"+p).decode().strip()}"\n' for p in FORMAL)
 guard+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guard+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 guard+=''.join(f"          printf '%s  %s\\n' '{h}' '{p}' | shasum -a 256 -c -\n" for p,h in sorted(pins.items()))
 head=once(head,"          printf 'DUO_METAL_ADMISSION source=pass\\n' >&3\n",guard+"          printf 'DUO_METAL_ADMISSION source=pass\\n' >&3\n")
 begin="          python3 -I -B - \"$root/source/"+SOURCE+"/classifier.py\" >&4 <<'PY'\n"
 result=head+begin+'\n'.join('          '+l for l in derived.rstrip('\n').splitlines())+end+tail
 need('timeout-minutes: 8' in result and "github.run_attempt == '1'" in result and result.count('metal-version-category=')==1 and 'upload-artifact' not in result and 'downloadComponent' not in result and 'codesign' not in result and 'simctl' not in result and 'workflow_dispatch' not in result,'no alternate action')
 return result,pins,counts
def verify(repo,parent,head):
 result,_,_=render(repo,parent)
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==result.encode(),'exact sole workflow activation')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_METAL_ADMISSION_CLASSIFIER_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
