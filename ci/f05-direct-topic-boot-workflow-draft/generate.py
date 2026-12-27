"""Dormant exact F05 direct boot-policy structural workflow; never dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
FAILED='ebebb89d2495f2d0f2f57829ce53d0ff07421347';FAILED_TREE='051ab94fa0d78640dbf092d0119c18e27d5c61d5'
FAILED_PARENT='cd8d697f4f8edfbdfbd3d5a15e26c2df49f02c99'
TEMPLATE='.github/workflows/duo-f05-direct-topic-structural-v1.yml';TEMPLATE_SHA='62d7ab50761c8850a5d0a872c036b877304825e2a2e14ea9b38c60b9cb18fb47'
FAILED_MESSAGE='Verify actual F05 direct topic source chooser with strict original [duo-f05-direct-topic-structural-v1]'
BOOT_FREEZE='a65047cb0faccd8b08304cf7c34eb17a127667cc';BOOT_TREE='b576d29f9d97578214025cf8b9e967c775518ff4'
EPUB_FREEZE='4684cd2a7122c6645ff08d50972e7b9168a79f4e';EPUB_TREE='c04b3af57a4716087ab9f4cc39eca9bba4aea5cd'
EPUB_HELPER='ci/epub-targeted-boot-retry-draft/boot_retry.py';EPUB_SHA='58c3da196816bf4e36c15c0d5792a329dc16621e93334cedbba34e2fead45de3'
RECEIPT_FREEZE='364d621d90ec510364874c54c4aaef0689ec0064';RECEIPT_TREE='f4f8fadcb0e6f2fdd136ca5e237da475cfa9be78'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';FORMAL_PATHS=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
BOOT='ci/f05-direct-topic-boot-policy-draft';RECEIPT='ci/f05-direct-topic-boot-receipt-draft';OLD_RECEIPT='ci/f05-direct-topic-receipt-draft'
DIR='ci/f05-direct-topic-boot-workflow-draft'
NEW='.github/workflows/duo-f05-direct-topic-boot-policy-v1.yml'
MESSAGE='Verify actual F05 direct topic chooser with exact pre-phone boot readiness and strict original [duo-f05-direct-topic-boot-policy-v1]'
DEPTH=512
BOOT_PINS={
 'README.md':'0a92b308d0f80348e6dd6b5a53e3aa5d01a6f9b5ed91ea0c79ac5f80325f6684',
 'boot_policy.py':'e72aa2bcfb70430899c01b261a4e1bb8fa312a97cc69e153f3acb44be9d76f95',
 'test_policy.py':'1b45ef09d7ed1e912f502b98e6b42ab81320ec8019242d2894824f5abe773743',
}
RECEIPT_PINS={
 'README.md':'2ce79b8f714ff9961db163e0557828bd80d63d87ab1673aa845ca1967b838110',
 'pack_worker.py':'15172fe3f59cf34e1fb5972f26058ce292815fdab0bcca1c6bd74517c053f1b5',
 'receipt.py':'9c2b8125655801663c545e1f9f2dbf118278b46a396a56d65c5b7aa66d39d00b',
 'run.py':'dd5c0fbbd4db00fe25c16fb89ca53a0831c04a76a169a0096d2652eb8aba55da',
 'test_receipt.py':'ed3ecfad3bee13f1d7796cb45b90d5aeed826c23f81b7b872b8c8c899fee6eb8',
}
FILES=('README.md','generate.py','test_wiring.py')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,path):return git(repo,'ls-tree','-z',ref,'--',path)
def blob(repo,ref,path):
 need(re.fullmatch(rb'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(path.encode())+rb'\0',row(repo,ref,path)),'unsafe tracked pin '+path)
 return git(repo,'show',ref+':'+path)
def once(text,a,b,n=1):
 need(text.count(a)==n,'exact failed template anchor '+a[:80]);return text.replace(a,b)
def block(text,start,end):
 need(text.count(start)==text.count(end)==1,'exact template boundaries');a=text.index(start)+len(start);b=text.index(end,a)
 return text[:a],text[a:b],text[b:]
def freeze(repo,parent,ref,tree):
 need(re.fullmatch(r'[a-f0-9]{40}',ref) and re.fullmatch(r'[a-f0-9]{40}',tree),'actual source freeze required')
 need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze tree');git(repo,'merge-base','--is-ancestor',ref,parent)
def package(repo,parent,ref,folder,pins):
 need(row(repo,parent,folder)==row(repo,ref,folder),'exact source package tree '+folder)
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={folder+'/'+n for n in pins},'exact source package inventory')
 for n,h in pins.items():need(sha(blob(repo,parent,folder+'/'+n))==h,'exact source package pin '+n)
 return {folder+'/'+n:h for n,h in pins.items()}
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent history')
 need(not row(repo,parent,NEW),'new workflow already exists')
 freezes=((FAILED,FAILED_TREE),(BOOT_FREEZE,BOOT_TREE),(EPUB_FREEZE,EPUB_TREE),(RECEIPT_FREEZE,RECEIPT_TREE))
 for ref,tree in freezes:freeze(repo,parent,ref,tree)
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_PATHS),'formal product scope drift')
 raw=blob(repo,FAILED,TEMPLATE);need(sha(raw)==TEMPLATE_SHA and blob(repo,parent,TEMPLATE)==raw,'exact actual failed F05 workflow')
 t=raw.decode();begin="          cat > ../inputs <<'END'\n";end='          END\n'
 a,body,b=block(t,begin,end);pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None,'prior pin syntax')
  h,path=m.groups();need(path not in pins and sha(blob(repo,FAILED,path))==sha(blob(repo,parent,path))==h,'prior pin drift '+path);pins[path]=h
 need(len(pins)==166,'exact actual old F05 pin inventory')
 need(sha(blob(repo,EPUB_FREEZE,EPUB_HELPER))==sha(blob(repo,parent,EPUB_HELPER))==EPUB_SHA,'exact owned status helper')
 for new in ({TEMPLATE:TEMPLATE_SHA,EPUB_HELPER:EPUB_SHA},package(repo,parent,BOOT_FREEZE,BOOT,BOOT_PINS),package(repo,parent,RECEIPT_FREEZE,RECEIPT,RECEIPT_PINS)):
  need(not set(new)&set(pins),'duplicate additional pin');pins.update(new)
 own=set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines());need(own=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for p in own:
  raw=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==raw,'exact generator checkout drift');pins[p]=sha(raw)
 need(len(pins)==179,'exact 179 input pins')
 need(a.count(TEMPLATE)+b.count(TEMPLATE)==3,'exact activation references')
 t=a.replace(TEMPLATE,NEW)+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b.replace(TEMPLATE,NEW)
 # Actual V1 shell has no ancestry delimiter; its first exact ref and
 # ledger start enclose all 26 old ancestry rows and six frozen trees.
 start='          git cat-file -e de2f9c57f752ec1bc0b961b2becc6a8107b866e5^{commit}\n'
 need(t.count(start)==1 and t.count(begin)==1,'exact prior ancestry start')
 i=t.index(start);j=t.index(begin,i);a,body,b=t[:i],t[i:j],t[j:];lines=body.splitlines();counts={};trees={};i=0
 while i<len(lines) and lines[i].startswith('          git cat-file -e '):
  m=re.fullmatch(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}',lines[i]);need(m is not None and i+2<len(lines),'exact old ancestry syntax')
  ref=m[1];need(ref not in counts and lines[i+1]==f'          git merge-base --is-ancestor {ref} HEAD','exact old ancestry check')
  n=re.fullmatch(r'          test "\$\(git rev-list --count '+ref+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2]);need(n is not None and int(n[1])==int(git(repo,'rev-list','--count',ref+'..'+FAILED)),'exact failed ancestry count')
  git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1;i+=3
 need(len(counts)==26,'exact previous ancestry count')
 for line in lines[i:]:
  m=re.fullmatch(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"',line);need(m is not None,'exact previous freeze tree syntax')
  ref,tree=m.groups();need(ref in counts and ref not in trees,'exact previous freeze identity');freeze(repo,parent,ref,tree);trees[ref]=tree
 need(len(trees)==6,'exact previous freeze count')
 for ref,tree in freezes:
  need(ref not in counts,'distinct new freeze');counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1;trees[ref]=tree
 need(max(counts.values())+1<=DEPTH,'bounded shallow512 insufficient')
 t=a+''.join(f'          git cat-file -e {ref}^{{commit}}\n          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{n}"\n' for ref,n in counts.items())+''.join(f'          test "$(git rev-parse {ref}^{{tree}})" = "{tree}"\n' for ref,tree in trees.items())+b
 t=once(t,FAILED_MESSAGE,MESSAGE,2);t=once(t,FAILED_PARENT,parent,2)
 t=once(t,'name: F05 actual seeded direct topic source structural diagnostic','name: F05 actual seeded direct topic boot readiness and structural original')
 t=once(t,'name: Exact F05 direct chooser native and private original','name: Exact F05 direct chooser boot phases and private original')
 oldtree=git(repo,'rev-parse',FAILED+':ci').decode().strip();t=once(t,f'          test "$(git rev-parse HEAD:ci)" = "{oldtree}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 anchor='          shasum -a 256 -c ../inputs\n'
 t=once(t,anchor,anchor+f'          git ls-tree -r HEAD -- {BOOT} | cmp - <(git ls-tree -r {BOOT_FREEZE} -- {BOOT})\n          git ls-tree -r HEAD -- {RECEIPT} | cmp - <(git ls-tree -r {RECEIPT_FREEZE} -- {RECEIPT})\n          test -z "$(find {BOOT} {RECEIPT} -type l -print)"\n')
 anchor="          printf 'F05 DIRECT RUNNER SOURCE REGRESSIONS OK\\n' >&3\n"
 t=once(t,anchor,anchor+f'          phase=BOOT_POLICY_SOURCE\n          run_regression BOOT-POLICY {BOOT}/test_policy.py python3 -B {BOOT}/test_policy.py . "$GITHUB_SHA" -v\n          printf \'F05 DIRECT BOOT POLICY SOURCE REGRESSIONS OK\\n\' >&3\n')
 t=once(t,f'run_regression RECEIPT {OLD_RECEIPT} env F05_TEST_AGE="$temp/age/age" F05_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -I -B -m unittest discover -s {OLD_RECEIPT} -v',f'run_regression BOOT-RECEIPT {RECEIPT} env F05_TEST_AGE="$temp/age/age" F05_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -I -B -m unittest discover -s {RECEIPT} -v')
 t=once(t,'python3 -B '+OLD_RECEIPT+'/run.py --repo','python3 -B '+RECEIPT+'/run.py --repo')
 t=once(t,'"$runner_temp/f05-direct.XXXXXXXX"','"$runner_temp/f05-boot.XXXXXXXX"')
 t=once(t,'f05direct-transfer-','f05boot-transfer-',4);t=once(t,'f05direct-failed-','f05boot-failed-',3)
 t=once(t,'name: f05-direct-topic-structural-v1-','name: f05-direct-topic-boot-policy-v1-')
 t=once(t,'F05 DIRECT CIPHERTEXT SHA256 %s','F05 DIRECT BOOT POLICY CIPHERTEXT SHA256 %s')
 t=once(t,'F05 DIRECT CIPHERTEXT SEALED;','F05 DIRECT BOOT POLICY CIPHERTEXT SEALED;')
 need(t.count('actions/upload-artifact@')==1 and t.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and OLD_RECEIPT+'/run.py --repo' not in t and 'workflow_dispatch' not in t and 'secrets.' not in t,'sole new F05 boot-policy native sender')
 return t,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch('[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact one-path activation')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F05_BOOT_POLICY_WORKFLOW_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
