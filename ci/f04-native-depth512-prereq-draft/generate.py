"""Distinct dormant F04 case-by-case depth512 and exact prerequisite-only outer."""
import argparse,hashlib,subprocess as sp,sys,types,re
from pathlib import Path
DIR='ci/f04-native-depth512-prereq-draft';FILES=('README.md','generate.py','test_wiring.py')
OLD_TOP='c4457d00caa737abf75395a2509873b5dafec55c';OLD_TREE='fbe1b245bf57e3ad6b9fce4f860ccd1c51fa1395'
SETUP_FREEZE='fa0d5978fb082808079cdee33766c44942160cf2';SETUP_TREE='f17653b4520ddd2e5986e4d216b45f42b880747f'
SETUP='ci/docx-anchor-toolchain-v2-draft/setup.py';SETUP_SHA='ef2ac1749f7243e6eae20a40106771bb712357987a39c6f97a35c443099b2fb2'
SETUP_TEST='ci/docx-anchor-toolchain-v2-draft/test_setup.py';SETUP_TEST_SHA='fd10a1dd78648eb29a4be7b305fc602b384066a6b9dcf1223e663322eb5e48e3'
BASE='ci/f04-native-workflow-draft/generate.py';BASE_SHA='54a316959b9fe00b943bfc6021b992aa112c6ee4b6e201d997fc4da89d4fbea9'
V2='ci/f04-negative-v2-workflow-draft/generate.py';V2_SHA='c55afd760faa8ed222ed990a57bd6ed3b9c3ecfd825f02eb1457959e2a644a19'
CASES={
 'negative':('ci/f04-negative-v3-workflow-draft','88b90d36ffea57596bf39456ede8a864ae555848f8f21adc78e4f9638bcfba9f','.github/workflows/duo-f04-negative-structural-v3-prereq512.yml','Verify F04 negative decision v3 with exact 27.3 prerequisites depth512 [duo-f04-negative-structural-v3-prereq512]','f04v3p512','f04-negative-structural-v3-prereq512'),
 'interrupted':('ci/f04-interrupted-workflow-draft','ec7f151cca6a87d960bc148e3e50917327004b97cff383dac1b246fe768780e0','.github/workflows/duo-f04-interrupted-structural-v1-prereq512.yml','Verify direct F04 interrupted suggestion with exact 27.3 prerequisites depth512 [duo-f04-interrupted-structural-v1-prereq512]','f04interruptp512','f04-interrupted-structural-v1-prereq512')
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact tracked source '+p);return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact template anchor '+a[:80]);return t.replace(a,b)
def module(raw,p,name,extra=None):
 m=types.ModuleType(name);m.__file__=str(p);m.__dict__.update(extra or {});exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def frozen(repo,parent,path,h):
 b=blob(repo,parent,path);need(sha(b)==h and (repo/path).read_bytes()==b,'exact local frozen source '+path);return b
def prior(repo,parent,case):
 folder,h,*_=CASES[case];path=folder+'/generate.py'
 raw=frozen(repo,parent,path,h);need(blob(repo,OLD_TOP,path)==raw and row(repo,parent,folder)==row(repo,OLD_TOP,folder),'exact prior case package')
 v2=frozen(repo,parent,V2,V2_SHA);base=frozen(repo,parent,BASE,BASE_SHA)
 # Only the old nested depth-ceiling and actual bounded fetch transformations.
 b=base.decode();b=once(b,'+10<=256','+10<=512');b=once(b,'bounded depth256 insufficient','bounded depth512 insufficient');b=once(b,'--depth=256','--depth=512')
 v=once(v2.decode(),'distance+2<=256','distance+2<=512')
 t=once(raw.decode(),'d+2<=256','d+2<=512')
 t=once(t,'text=m.render(repo,parent)','text=depth_render(m,repo,parent)')
 def depth_render(original,rr,ref):
  m=module(v,rr/V2,'f04_v2_depth512');loader=original.original
  def original_depth(r,p):
   checked=loader(r,p);need(sha(Path(checked.__file__).read_bytes())==BASE_SHA,'exact checked base loader')
   return module(b,r/BASE,'f04_base_depth512')
  m.original=original_depth
  return m.render(rr,ref)
 top=module(t,repo/path,'f04_case_depth512',{'depth_render':depth_render})
 return top,top.render(repo,parent)
def render(repo,parent,case):
 repo=Path(repo).resolve();need(case in CASES and re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact case/full history')
 folder,h,new,message,prefix,artifact=CASES[case]
 for ref,tree in ((OLD_TOP,OLD_TREE),(SETUP_FREEZE,SETUP_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze');git(repo,'merge-base','--is-ancestor',ref,parent)
 need(not row(repo,parent,new) and not git(repo,'log','--format=%H',OLD_TOP+'..'+parent,'--',new),'fresh distinct path')
 old,t=prior(repo,parent,case)
 need(not git(repo,'log','--format=%H',OLD_TOP+'..'+parent,'--',old.NEW),'past actual case activation; review rather than rerun')
 s=frozen(repo,parent,SETUP,SETUP_SHA);need(blob(repo,SETUP_FREEZE,SETUP)==s,'exact established prerequisite source')
 m=module(s,repo/SETUP,'f04_exact_prerequisites');extra={SETUP:SETUP_SHA,SETUP_TEST:SETUP_TEST_SHA}
 for p,d in m.PINS.items():extra[p]=d
 for p,d in extra.items():need(sha(blob(repo,parent,p))==sha(blob(repo,SETUP_FREEZE,p))==d,'exact prerequisite pin '+p)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+f for f in FILES},'exact new outer inventory')
 for p in own:
  raw=blob(repo,parent,p);need((repo/p).read_bytes()==raw,'exact local source');extra[p]=sha(raw)
 oldpins={p:d for d,p in re.findall(r'(?m)^          ([0-9a-f]{64})  ([A-Za-z0-9_/.-]+)$',t)}
 for p in set(extra)&set(oldpins):need(extra[p]==oldpins[p],'exact same prior pin');extra.pop(p)
 t=once(t,old.NEW,new,3);t=once(t,old.MESSAGE,message,2)
 t=once(t,old.TITLE,old.TITLE+' exact prerequisites depth512')
 t=t.replace(old.PREFIX+'-',prefix+'-');t=once(t,'name: '+old.ARTIFACT+'-', 'name: '+artifact+'-')
 tail=t.split('          phase=ENCRYPTOR\n',1)[1]
 # Preserve original native/receipt/video/cleanup tail exactly except aliases.
 anchors=''
 for ref,tree in ((OLD_TOP,OLD_TREE),(SETUP_FREEZE,SETUP_TREE)):
  count=int(git(repo,'rev-list','--count',ref+'..'+parent))+1;need(count+1<=512,'bounded512 new ancestor')
  anchors+=f'          git cat-file -e {ref}^{{commit}}\n          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{count}"\n          test "$(git rev-parse {ref}^{{tree}})" = {tree}\n'
 t=once(t,'          # END EXACT V2 ANCESTRY\n',anchors+'          # END EXACT V2 ANCESTRY\n')
 t=once(t,'          INPUTS\n          shasum',''.join('          '+d+'  '+p+'\n' for p,d in sorted(extra.items()))+'          INPUTS\n          shasum')
 mark='          test -z "$(git status --short --untracked-files=all)"\n'
 t=once(t,mark,'          run_regression EXACT-PREREQUISITES '+SETUP_TEST+' python3 -I -B '+SETUP_TEST+' "$PWD" -q\n'+mark)
 a=t.index('          phase=TOOLCHAIN\n');b=t.index('          phase=ENCRYPTOR\n',a);old_part=t[a:b]
 need(old_part.count('          c.xcode();c.metal();c.generator_fetch();c.generator_install()\n')==1 and "'version']=='27.3'" in old_part,'exact historical toolchain/runtime gates')
 new_part='''          phase=TOOLCHAIN
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          runner_account=$(/usr/bin/id -un)
          [[ "$runner_account" =~ ^[A-Za-z_][A-Za-z0-9_.-]{0,63}$ ]]
          export USER="$runner_account" LOGNAME="$runner_account"
          python3 -I -B '''+SETUP+''' toolchain 3>&-
          phase=RUNTIME
          python3 -I -B '''+SETUP+''' runtime 3>&-
'''
 t=t[:a]+new_part+t[b:]
 need(t.split('          phase=ENCRYPTOR\n',1)[1]==tail,'exact native/encrypted/receipt/cleanup tail')
 need(t.count('--depth=512 ')==1 and t.count('actions/upload-artifact@')==1 and t.count('python3 -B '+old.SENDER+'/run.py --repo')==1 and 'workflow_dispatch' not in t,'one bounded exact case')
 return t,{**oldpins,**extra}
def verify(repo,parent,head,case):
 new,message=CASES[case][2:4]
 need(re.fullmatch('[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==message,'exact activation')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+new and row(repo,head,new).startswith('100644 blob ') and blob(repo,head,new)==render(repo,parent,case)[0].encode(),'one exact workflow path')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--case',required=True,choices=CASES);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head,a.case);print('F04 DEPTH512 PREREQ SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent,a.case)[0])
