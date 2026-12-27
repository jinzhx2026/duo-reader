"""Dormant exact EPUB16 prequit terminal witness workflow; never dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
FAILED='be5eba5e8cd0a1189a27e6b5ce66c7c93008a8bb';FAILED_TREE='44cedba6256712ce32afb1b63fa70218ee898232'
FAILED_PARENT='7f683d6fb48126ffae19a7d7f92f13721d3b93b7'
TEMPLATE='.github/workflows/duo-epub16-targeted-boot-policy-v1.yml';TEMPLATE_SHA='11944bb1c83883705ba2b011ab74d4ba10557b0845298eefd046e0d60da46d6c'
FAILED_MESSAGE='Verify targeted EPUB16 with same-UUID boot readiness and one untouched original [duo-epub16-targeted-boot-policy-v1]'
BOUNDARY_FREEZE='8023200435b7e842f48b01474d9af52dc5585b5c';BOUNDARY_TREE='7b3bf24b59898af80bcd48d7abbba7cc9781b6d1'
WITNESS_FREEZE='73f118fd761b1503bc6a95afa05569e48b4c9db0';WITNESS_TREE='14c585c2da5ce53dbdde568a75c9984f4b27818c'
RECEIPT_FREEZE='23619709025513220e6dda655a23561bcb498c81';RECEIPT_TREE='5761887bd866fce6bc988da08748e722d6f75362'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';FORMAL_PATHS=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
BOUNDARY='ci/epub16-boundary-recovery-draft';WITNESS='ci/epub16-prequit-witness-draft';RECEIPT='ci/epub16-prequit-receipt-draft';OLD_RECEIPT='ci/epub-targeted-boot-receipt-draft'
DIR='ci/epub16-prequit-workflow-draft';NEW='.github/workflows/duo-epub16-prequit-original-v1.yml'
MESSAGE='Verify targeted EPUB16 prequit witness with exact original coverage [duo-epub16-prequit-original-v1]';DEPTH=512
BOUNDARY_PINS={'README.md':'d7d901905dfe8158a65a8e4221863530699134f95a1f2e970461031cbbcba8f2','capture.py':'b85f478918d33d2093cd783e296c0a8d7e22691746c9b8439e87f0c9226dc9b4','pack_worker.py':'02e73ebef5eff2cc484d820938201728bc9c3ad4e67c714a49524aa940ea49cf','receipt.py':'44e526f9911ce6a8411476720602801aa118ec7e98bba564993f1a1d1563f337','run.py':'7ce5e2e6ec2b51e2c156e6f3b5a6ae5c3a4dd0d6ea84800bc53fc548a4f4448b','test_boundary.py':'2effda23bdd5001365fcb3d1334bc48b28f2398383f3f1e12abc6da0eb20f609'}
WITNESS_PINS={'README.md':'819098c66f67fbd381143d4917d10cedb07ad8996eb2d89142f3740d656a9564','closure.py':'65f17025905abc152bbdc80d65f615ef4896473816ad8f7fa1b79cb68c1acd12','test_closure.py':'0d7f165b57be36ad59e76c47e70f4164a448c3676af8d30c80ef26606714f9b1'}
RECEIPT_PINS={'README.md':'d5c21600bff0f99d55cedeff8cdf4357758f25b563f33a16195d3b2300cc94ca','pack_worker.py':'d55a6d516242210dd1e01af857ac334e3251146829dd2d32e76e99f0f4512e54','receipt.py':'46443bfef4bcd5edaf5350623e6c551220fb7c293c90f16c4042979585e21351','run.py':'a0c15b32636e62d48cc80cca1800139f732947f3c08eceac5bb5a3c1cde1b158','test_receipt.py':'83fef507845c7cd14ff3f46a8d2663b6b941ef62a12e068f6a6ce47b7c0bd0ca'}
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
 for ref,tree in ((FAILED,FAILED_TREE),(BOUNDARY_FREEZE,BOUNDARY_TREE),(WITNESS_FREEZE,WITNESS_TREE),(RECEIPT_FREEZE,RECEIPT_TREE)):freeze(repo,parent,ref,tree)
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_PATHS),'formal product scope drift')
 raw=blob(repo,FAILED,TEMPLATE);need(sha(raw)==TEMPLATE_SHA and blob(repo,parent,TEMPLATE)==raw,'exact actual failed V1 workflow')
 t=raw.decode();begin="          cat > ../inputs <<'END'\n";end='          END\n'
 a,body,b=block(t,begin,end);pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None,'old pin syntax')
  h,path=m.groups();need(path not in pins and sha(blob(repo,FAILED,path))==sha(blob(repo,parent,path))==h,'prior pin drift '+path);pins[path]=h
 need(len(pins)==88,'exact actual BOOT workflow pin count')
 for new in ({TEMPLATE:TEMPLATE_SHA},package(repo,parent,BOUNDARY_FREEZE,BOUNDARY,BOUNDARY_PINS),package(repo,parent,WITNESS_FREEZE,WITNESS,WITNESS_PINS),package(repo,parent,RECEIPT_FREEZE,RECEIPT,RECEIPT_PINS)):
  need(not set(new)&set(pins),'duplicate additional pin');pins.update(new)
 own=set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())
 need(own=={DIR+'/'+n for n in FILES},'exact outer source inventory')
 for p in own:
  data=blob(repo,parent,p);need((repo/p).read_bytes()==data and (repo/p).resolve()==repo/p,'own source drift');pins[p]=sha(data)
 need(len(pins)==106,'exact 106 input pins')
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
 need(len(counts)==11,'exact previous ancestors')
 for line in lines[i:]:
  m=re.fullmatch(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = ([a-f0-9]{40})',line);need(m is not None,'exact previous freeze tree syntax')
  ref,tree=m.groups();need(ref in counts and ref not in trees,'previous freeze identity');freeze(repo,parent,ref,tree);trees[ref]=tree
 need(len(trees)==6,'exact previous freeze count')
 for ref,tree in ((FAILED,FAILED_TREE),(BOUNDARY_FREEZE,BOUNDARY_TREE),(WITNESS_FREEZE,WITNESS_TREE),(RECEIPT_FREEZE,RECEIPT_TREE)):
  need(ref not in counts,'distinct new freeze');counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1;trees[ref]=tree
 need(max(counts.values())+1<=DEPTH,'bounded shallow512 insufficient')
 t=a+''.join(f'          git cat-file -e {ref}^{{commit}}\n          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{n}"\n' for ref,n in counts.items())+''.join(f'          test "$(git rev-parse {ref}^{{tree}})" = {tree}\n' for ref,tree in trees.items())+b
 t=once(t,FAILED_MESSAGE,MESSAGE,2)
 t=once(t,'name: EPUB16 exact same-UUID boot readiness and targeted original','name: EPUB16 prequit witness and exact original coverage')
 t=once(t,FAILED_PARENT,parent,3)
 need(t.count('--depth=512 ')==1,'exact old bounded fetch depth')
 oldtree=git(repo,'rev-parse',FAILED+':ci').decode().strip()
 t=once(t,f'          test "$(git rev-parse HEAD:ci)" = "{oldtree}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 anchor='          shasum -a 256 -c ../inputs\n'
 t=once(t,anchor,anchor+''.join(f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {ref} -- {folder})\n' for folder,ref in ((BOUNDARY,BOUNDARY_FREEZE),(WITNESS,WITNESS_FREEZE),(RECEIPT,RECEIPT_FREEZE)))+f'          test -z "$(find {BOUNDARY} {WITNESS} {RECEIPT} -type l -print)"\n')
 anchor="          printf 'EPUB16 SOURCE REGRESSIONS OK\\n' >&3"
 t=once(t,anchor,f'          run_regression PREQUIT-WITNESS {WITNESS}/test_closure.py python3 -B {WITNESS}/test_closure.py . -v\n          run_regression PREQUIT-RECEIPT {RECEIPT} python3 -I -B -m unittest discover -s {RECEIPT} -v\n'+anchor)
 t=once(t,f'run_regression AGE-ROUNDTRIP {OLD_RECEIPT} env EPUB16_TEST_AGE="$temp/age/age" EPUB16_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -I -B -m unittest discover -s {OLD_RECEIPT} -v',f'run_regression AGE-ROUNDTRIP {RECEIPT} env EPUB16_TEST_AGE="$temp/age/age" EPUB16_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -I -B -m unittest discover -s {RECEIPT} -v')
 t=once(t,'python3 -B '+OLD_RECEIPT+'/run.py --repo','python3 -B '+RECEIPT+'/run.py --repo')
 t=once(t,'epub16-boot-transfer-','epub16-prequit-transfer-',3)
 t=once(t,'"$runner_temp/epub16-boot.XXXXXXXX"','"$runner_temp/epub16-prequit.XXXXXXXX"')
 t=once(t,'name: epub16-targeted-boot-policy-v1-','name: epub16-prequit-original-v1-')
 t=once(t,'EPUB16 BOOT POLICY CIPHERTEXT SHA256 %s','EPUB16 PREQUIT CIPHERTEXT SHA256 %s')
 need(t.count('actions/upload-artifact@')==1 and t.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and OLD_RECEIPT+'/run.py --repo' not in t and 'workflow_dispatch' not in t and 'secrets.' not in t,'sole prequit native sender')
 return t,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch(r'[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact one-path activation')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('EPUB16_PREQUIT_WORKFLOW_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
