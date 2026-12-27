"""Narrow dormant minimal App/Share/XCT compile outer from exact successful V2 shell."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR='ci/f02-f03-minimal-app-compile-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
EXEC='ci/f02-f03-minimal-app-compile-draft';INTEGRATION='ci/f02-f03-minimal-integration-draft'
NEW='.github/workflows/duo-f02-f03-minimal-app-compile-v1.yml';MESSAGE='Compile exact minimal F02 F03 App Share XCTest only [duo-f02-f03-minimal-app-compile-v1]'
NAMESPACE='f02-f03-minimal-app-compile-v1';MARKER='F02_F03_MINIMAL_APP_COMPILE';STATIC='F02 F03 MINIMAL APP COMPILE SOURCE ONLY OK';SCHEMA='F02-F03-MINIMAL-APP-COMPILE-1'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
V2='0b9ce71593640b277b335b33a74f38ff71419ee7';V2_TREE='f08a2920f9f598d7ba6f5e5c10c6a7ee7a34f2ae'
V2_PARENT='450ee51a9513b314f5f258800f0358cf60280361';V2_PARENT_TREE='239cb636f9f2a19ff8f0fb4e44faec27d2b7fb37'
V2_MESSAGE='Verify exact F02 F03 Swift host regressions with observed Xcode RC SDK identity [duo-f02-f03-exact-host-regression-v2]'
V2_WORKFLOW='.github/workflows/duo-f02-f03-exact-host-regression-v2.yml';V2_WORKFLOW_SHA='c9a24d65ce147dddf9618e86ce87a4901beb19ce8be9a50d1190b10a4f352d20'
V2_SOURCE='768fd688631335f88d94c93edb14aa2e116ff529';V2_SOURCE_TREE='f8fc51bbe168398ff8458357111fd77a73e197ee'
RESULT='80f3f4f6ae009c6a369a92607423790410798222';RESULT_TREE='79081d0c552c421996a0dce3991505a28115dfdd'
RESULT_NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';RESULT_NOTE_SHA='606dc66f8fba1e9f499034832c44e0dfd20a5394e42eb626fbf1a46ab668761b'
MID='72f868968977bc55be64d1bd9c673a92572f928f';MID_TREE='85cb74f41060fada64e6828f853d7e8dec7813ac'
SOURCE='f76f7c89994735febd62e50c5e13002ef4989e37';SOURCE_TREE='c488fdf5c6a222c56327e50877abdd441b8b114c'
FREEZES=((BASE,'bee549ee1df1ceaa7c6ca7d27088e8b2815ab907'),(V2_SOURCE,V2_SOURCE_TREE),(V2_PARENT,V2_PARENT_TREE),(V2,V2_TREE),(MID,MID_TREE),(RESULT,RESULT_TREE),(SOURCE,SOURCE_TREE))
PINS={
 V2_WORKFLOW:V2_WORKFLOW_SHA,
 'ci/f02-f03-host-execution-v2-draft/invoke.py':'e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d',
 'ci/strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d',
 'ci/modular-compile-final-audit-draft/audit.py':'17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927',
 'ci/modular-compile-gate-draft/gate.py':'032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4',
 'ci/duo-pose-metal-toolchain-draft/run.py':'337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05',
 'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',
 'ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c',
 'ci/combined39-b-early-receiver-draft/verify.py':'d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b',
 'project.yml':'2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82'}
PACKAGES=((INTEGRATION,MID,{'README.md':'9fa92e08df449448b7eedc2b2506ac00a584d5298747b206ce1d8821f6e1bb5b','hashes.json':'f3b091b17fe8f6ac809422c11dbf884006b03aad6dd1042f5d5fa1b842fe1229','minimal-integration.patch':'cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45','test_source.py':'8d3b801b2f9dbf0b7de30dc0daf263961a29740ec3c4f480a231a30c19cd23cd'}),
 (EXEC,SOURCE,{'README.md':'c2d093da4461b01d7fe22d36fa09db95ef2802dbe9c769f17ba70ee51f9a3885','invoke.py':'1178243605689e5ed512a607f22ed2da62d02abc357d38d193cb999d076e88ab','receipt.py':'c2b80966d66449907407249e3cec32677a18c6429aa371ff97b4aecef5568acb','scope.py':'71fd85e680fee3487a12d49640180178601b405aec76385aeba8fa96610cec41','test_execution.py':'2a404042079950553419542804b272eed400432f4f59372aecb5b2c61490de24'}))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p);return git(repo,'show',ref+':'+p)
def change(t,a,b,count=1):
 need(t.count(a)==count,'exact outer transform anchor '+a[:90])
 return t.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false' and git(repo,'rev-parse',parent).decode().strip()==parent and not row(repo,parent,NEW) and not git(repo,'log','--format=%H',SOURCE+'..'+parent,'--',NEW),'exact fresh parent')
 for ref,tree in FREEZES:
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact historical source tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 for p in PROD:need(row(repo,parent,p)==row(repo,BASE,p),'formal source drift '+p)
 need(git(repo,'show','-s','--format=%P',V2).decode().strip()==V2_PARENT and git(repo,'show','-s','--format=%B',V2).decode().rstrip('\n')==V2_MESSAGE and git(repo,'diff','--no-renames','--name-status',V2_PARENT,V2,'--').decode().strip()=='A\t'+V2_WORKFLOW,'exact prior actual V2 direct child')
 raw=blob(repo,V2,V2_WORKFLOW);need(sha(raw)==V2_WORKFLOW_SHA==sha(blob(repo,parent,V2_WORKFLOW)) and not git(repo,'log','--format=%H',V2+'..'+parent,'--',V2_WORKFLOW),'unchanged actual successful V2 template')
 note=blob(repo,RESULT,RESULT_NOTE);need(sha(note)==RESULT_NOTE_SHA and '52072311447'.encode() in note and '实际成功且独立加密回执认证'.encode() in note,'exact documented actual prior result')
 pins={}
 def add(n,h):
  need((n not in pins or pins[n]==h) and sha(blob(repo,parent,n))==h,'exact input '+n);pins[n]=h
 for n,h in PINS.items():add(n,h)
 for folder,ref,hashes in PACKAGES:
  need(row(repo,parent,folder)==row(repo,ref,folder),'exact frozen package '+folder)
  need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={folder+'/'+n for n in hashes},'exact package inventory')
  for n,h in hashes.items():add(folder+'/'+n,h)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for p in own:add(p,sha(blob(repo,parent,p)))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 counts={ref:int(git(repo,'rev-list','--count',ref+'..'+parent))+1 for ref,_ in FREEZES};need(max(counts.values())+8<512,'bounded512 reserve')
 t=raw.decode()
 # Replace only the prior actual ancestry/pin block. No old host tests or pins invoked.
 a=t.index('          git cat-file -e ');b=t.index("          cat > ../inputs <<'END'\n",a);z=t.index('          shasum -a 256 -c ../inputs\n',b)
 ancestry=''.join('          git cat-file -e '+r+'^{commit}\n          git merge-base --is-ancestor '+r+' HEAD\n          test "$(git rev-list --count '+r+'..HEAD)" = "'+str(counts[r])+'"\n' for r,_ in FREEZES)
 ancestry+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+tree+'"\n' for r,tree in FREEZES)
 ancestry+='          test "$(git show '+RESULT+':'+RESULT_NOTE+' | shasum -a 256 | cut -d\' \' -f1)" = "'+RESULT_NOTE_SHA+'"\n'
 block="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+n+'\n' for n,h in sorted(pins.items()))+"          END\n"
 t=t[:a]+ancestry+block+t[z:]
 t=change(t,'name: F02 F03 exact Apple Swift host regressions V2','name: F02 F03 minimal App Share XCTest compile only')
 t=change(t,'    paths: ['+V2_WORKFLOW+']','    paths: ['+NEW+']')
 t=change(t,"$(printf 'A\\t%s' "+V2_WORKFLOW+")","$(printf 'A\\t%s' "+NEW+")")
 t=change(t,'git ls-tree HEAD -- '+V2_WORKFLOW+' |','git ls-tree HEAD -- '+NEW+' |')
 t=change(t,V2_MESSAGE,MESSAGE,2)
 t=change(t,"github.event.before == '"+V2_PARENT+"'","github.event.before == '"+parent+"'")
 t=change(t,'          base='+V2_PARENT,'          base='+parent)
 t=change(t,'          timeout-minutes: 40','          timeout-minutes: 60') if '          timeout-minutes: 40' in t else change(t,'    timeout-minutes: 40','    timeout-minutes: 60')
 t=change(t,'Exact F02 F03 Swift host regressions V2 and private diagnostic','Exact minimal App Share XCTest compilation and private diagnostic')
 t=change(t,'test "$(git rev-parse HEAD:ci)" = "bf11031a1e288ab98bcfd51675d5879447881d30"','test "$(git rev-parse HEAD:ci)" = "'+git(repo,'rev-parse',parent+':ci').decode().strip()+'"')
 t=change(t,'ci/f02-f03-host-execution-v2-draft/test_execution.py',EXEC+'/test_execution.py')
 t=change(t,'ci/f02-f03-host-execution-v2-draft/invoke.py --repo',EXEC+'/invoke.py --repo')
 t=change(t,'F02 F03 EXACT HOST REGRESSION V2 SOURCE ONLY OK',STATIC)
 t=change(t,'phase=HOST_REGRESSION','phase=APP_COMPILE')
 t=change(t,'F02-F03-EXACT-HOST-REGRESSION-2',SCHEMA,2)
 t=change(t,'F02_F03_HOST_REGRESSION_V2',MARKER)
 t=change(t,'0<s.st_size<=1<<20','0<s.st_size<=4<<20')
 t=t.replace('HOST_FALLBACK','COMPILE_FALLBACK').replace('HOST_ENVELOPE','COMPILE_ENVELOPE')
 t=t.replace('f02-f03-host-v2',NAMESPACE).replace('f02-f03-exact-host-regression-v2-'+chr(36)+'{{ github.run_id }}',NAMESPACE+'-'+chr(36)+'{{ github.run_id }}')
 t=change(t,'Transfer only host regression ciphertext','Transfer only minimal compile ciphertext')
 t=change(t,'Preserve actual host regression and transfer outcome','Preserve actual compile and transfer outcome')
 t=change(t,'Remove only this host regression transfer','Remove only this minimal compile transfer')
 anchor='          [[ -s "$transfer/diagnostics.age" && -f "$transfer/diagnostics.age" && ! -L "$transfer/diagnostics.age" ]]\n'
 t=change(t,anchor,anchor+'          test "$(wc -c < "$transfer/diagnostics.age" | tr -d \' \')" -le 5242880\n')
 return t,pins,counts
def verify(repo,parent,head):
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact new direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob '),'unique regular workflow addition')
 need(blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact rendered child')
 return True
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head)
 else:print(render(a.repo,a.parent)[0],end='')
