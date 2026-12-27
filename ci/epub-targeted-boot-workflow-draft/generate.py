"""Dormant exact EPUB16 boot-policy targeted original workflow, never dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
FAILED='29b12e4a4b89eb6c96745f0168eb4bee690eabbc';FAILED_TREE='223c52927fc37f201c82ffbac7e3cda79c675061'
FAILED_PARENT='3ad69e3740e5b8a511213b250d434ad4452cbe85'
TEMPLATE='.github/workflows/duo-epub16-targeted-original-v1.yml';TEMPLATE_SHA='c7732c3309808e2d301d18262f4acd30c0bb5dbcc6a307d213d292f2db2f673c'
FAILED_MESSAGE='Verify targeted EPUB16 shelf return and nonzero reopen with one untouched original [duo-epub16-targeted-original-v1]'
BOOT_FREEZE='4684cd2a7122c6645ff08d50972e7b9168a79f4e';BOOT_TREE='c04b3af57a4716087ab9f4cc39eca9bba4aea5cd'
RECEIPT_FREEZE='b086349f3e96e3dce4c37b755276005bcc203709';RECEIPT_TREE='57f4bf4343c9619867e2bb10cc1c93218286a6dd'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
FORMAL_PATHS=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
BOOT='ci/epub-targeted-boot-retry-draft';RECEIPT='ci/epub-targeted-boot-receipt-draft';OLD_RECEIPT='ci/epub-targeted-receipt-draft'
DIR='ci/epub-targeted-boot-workflow-draft'
NEW='.github/workflows/duo-epub16-targeted-boot-policy-v1.yml'
MESSAGE='Verify targeted EPUB16 with same-UUID boot readiness and one untouched original [duo-epub16-targeted-boot-policy-v1]'
DEPTH=512
BOOT_PINS={
 'README.md':'3e6517952641d7f087974ca022edb093c3d122b2e4938edd638a78e062a0d046',
 'boot_retry.py':'58c3da196816bf4e36c15c0d5792a329dc16621e93334cedbba34e2fead45de3',
 'test_boot_retry.py':'75f3978911aa053cb1d16fd238b38b6e74c523718a86c337e27bf51a67b8e7f8',
}
RECEIPT_PINS={
 'README.md':'ad6c910f9512181e67df8585b8d81e3afd56b8933b71b42bb54647bb03573497',
 'pack_worker.py':'13b7b5fa9ab2218e2b38edece2af916d34d6c2d491614b781f7101554b036559',
 'receipt.py':'4f3cd1f2f0fafef3863c5d780db67e1d311487a19ffd2b61abea29011ec455a8',
 'run.py':'896139dec63f052378274537a7c1f0e535855609d7a65560edacff18cbcfc0e0',
 'test_receipt.py':'805737632a5869f34de2d196eb1af39f8ebd9a5273c85c0c68aa52b2a8a3a13a',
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
 repo=Path(repo).resolve()
 need(re.fullmatch(r'[0-9a-f]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent history')
 need(not row(repo,parent,NEW),'new workflow already exists')
 for ref,tree in ((FAILED,FAILED_TREE),(BOOT_FREEZE,BOOT_TREE),(RECEIPT_FREEZE,RECEIPT_TREE)):freeze(repo,parent,ref,tree)
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_PATHS),'formal product scope drift')
 raw=blob(repo,FAILED,TEMPLATE);need(sha(raw)==TEMPLATE_SHA and blob(repo,parent,TEMPLATE)==raw,'exact actual failed V1 workflow')
 t=raw.decode();begin="          cat > ../inputs <<'END'\n";end='          END\n'
 a,body,b=block(t,begin,end);pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None,'old pin syntax')
  h,path=m.groups();need(path not in pins and sha(blob(repo,FAILED,path))==sha(blob(repo,parent,path))==h,'prior pin drift '+path);pins[path]=h
 need(len(pins)==76,'exact failed workflow pin count')
 for new in ({TEMPLATE:TEMPLATE_SHA},package(repo,parent,BOOT_FREEZE,BOOT,BOOT_PINS),package(repo,parent,RECEIPT_FREEZE,RECEIPT,RECEIPT_PINS)):
  need(not set(new)&set(pins),'duplicate additional pin');pins.update(new)
 own=set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())
 need(own=={DIR+'/'+n for n in FILES},'exact outer source inventory')
 for p in own:
  data=blob(repo,parent,p);need((repo/p).read_bytes()==data and (repo/p).resolve()==repo/p,'own source drift');pins[p]=sha(data)
 need(len(pins)==88,'exact 88 input pins')
 # Replace activation references outside the immutable prior template pin.
 need(a.count(TEMPLATE)+b.count(TEMPLATE)==4,'exact activation path count')
 t=a.replace(TEMPLATE,NEW)+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b.replace(TEMPLATE,NEW)
 start='          # BEGIN PINNED BASELINE ANCESTRY\n';stop='          # END PINNED BASELINE ANCESTRY'
 a,body,b=block(t,start,stop);lines=body.splitlines();counts={};trees={};i=0
 while i<len(lines) and lines[i].startswith('          git cat-file -e '):
  m=re.fullmatch(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}',lines[i]);need(m is not None and i+2<len(lines),'exact previous ancestry')
  ref=m[1];need(ref not in counts and lines[i+1]==f'          git merge-base --is-ancestor {ref} HEAD','exact previous ancestry check')
  n=re.fullmatch(r'          test "\$\(git rev-list --count '+ref+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2])
  need(n is not None and int(n[1])==int(git(repo,'rev-list','--count',ref+'..'+FAILED)),'exact failed ancestor count');git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1;i+=3
 need(len(counts)==8,'exact previous ancestors')
 for line in lines[i:]:
  m=re.fullmatch(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = ([a-f0-9]{40})',line);need(m is not None,'exact previous freeze tree syntax')
  ref,tree=m.groups();need(ref in counts and ref not in trees,'previous freeze identity');freeze(repo,parent,ref,tree);trees[ref]=tree
 need(len(trees)==3,'exact previous freeze count')
 for ref,tree in ((FAILED,FAILED_TREE),(BOOT_FREEZE,BOOT_TREE),(RECEIPT_FREEZE,RECEIPT_TREE)):
  need(ref not in counts,'distinct new freeze');counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1;trees[ref]=tree
 need(max(counts.values())+1<=DEPTH,'bounded shallow512 insufficient')
 t=a+''.join(f'          git cat-file -e {ref}^{{commit}}\n          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{n}"\n' for ref,n in counts.items())+''.join(f'          test "$(git rev-parse {ref}^{{tree}})" = {tree}\n' for ref,tree in trees.items())+b
 t=once(t,FAILED_MESSAGE,MESSAGE,2)
 t=once(t,'name: EPUB16 targeted original shelf return evidence','name: EPUB16 exact same-UUID boot readiness and targeted original')
 t=once(t,FAILED_PARENT,parent,3)
 t=once(t,'--depth=256 ',f'--depth={DEPTH} ')
 oldtree=git(repo,'rev-parse',FAILED+':ci').decode().strip()
 t=once(t,f'          test "$(git rev-parse HEAD:ci)" = "{oldtree}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 anchor='          shasum -a 256 -c ../inputs\n'
 t=once(t,anchor,anchor+f'          git ls-tree -r HEAD -- {BOOT} | cmp - <(git ls-tree -r {BOOT_FREEZE} -- {BOOT})\n          git ls-tree -r HEAD -- {RECEIPT} | cmp - <(git ls-tree -r {RECEIPT_FREEZE} -- {RECEIPT})\n          test -z "$(find {BOOT} {RECEIPT} -type l -print)"\n')
 anchor="          printf 'EPUB16 SOURCE REGRESSIONS OK\\n' >&3"
 t=once(t,anchor,f'          run_regression BOOT-POLICY {BOOT}/test_boot_retry.py python3 -B {BOOT}/test_boot_retry.py . -v\n          run_regression BOOT-RECEIPT {RECEIPT} python3 -I -B -m unittest discover -s {RECEIPT} -v\n'+anchor)
 t=once(t,f'run_regression AGE-ROUNDTRIP {OLD_RECEIPT} env EPUB16_TEST_AGE="$temp/age/age" EPUB16_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -I -B -m unittest discover -s {OLD_RECEIPT} -v',f'run_regression AGE-ROUNDTRIP {RECEIPT} env EPUB16_TEST_AGE="$temp/age/age" EPUB16_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -I -B -m unittest discover -s {RECEIPT} -v')
 t=once(t,'python3 -B '+OLD_RECEIPT+'/run.py --repo','python3 -B '+RECEIPT+'/run.py --repo')
 t=once(t,'epub16-transfer-','epub16-boot-transfer-',3)
 t=once(t,'"$runner_temp/epub16.XXXXXXXX"','"$runner_temp/epub16-boot.XXXXXXXX"')
 t=once(t,'name: epub16-targeted-original-v1-','name: epub16-targeted-boot-policy-v1-')
 # Public marker distinct and still one encrypted object / safe digest.
 t=once(t,'EPUB16 CIPHERTEXT SHA256 %s','EPUB16 BOOT POLICY CIPHERTEXT SHA256 %s')
 need(t.count('actions/upload-artifact@')==1 and t.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and OLD_RECEIPT+'/run.py --repo' not in t and 'workflow_dispatch' not in t and 'secrets.' not in t,'sole new boot-policy native sender')
 return t,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch(r'[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact one-path activation')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('EPUB16_BOOT_POLICY_WORKFLOW_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
