"""Distinct dormant Share / OS Open exact RC Metal runtime successors."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
FOLDER='ci/association-rc-metal-draft'
PDF='ci/pdf-deadline-rc-metal-draft';PDF_FREEZE='f1895b703ae472910e168db63640aa8f25269c7d';PDF_TREE='39693ef444b74558dff021239e86b38d0696af19';PDF_FOLDER_TREE='e222617c7da7b05a999796bf7cbd61348adcc888'
SHARE_ACT='9755fecd62d16d994a5a287e2b2ad0b2193ee097';SHARE_TREE='b32bea29c9f42ee1852ab8e8d3e4830bb11a8b76';SHARE_PARENT='b98f5cd86139912142e9e119789b90235c06c082'
SHARE_OLD='.github/workflows/duo-share-txt-cold-cleanup-decoder-d09.yml';SHARE_SHA='e21a3202188ce486cbfbbe2d4cd811f718fffe242b97d09fddf580b4806c25da';SHARE_MESSAGE='Verify actual Files Share TXT cold persistence with exact UUID cleanup and decoder preflight [duo-share-txt-cold-cleanup-decoder]'
OPEN='ci/os-open-span-workflow-draft';OPEN_GEN=OPEN+'/generate.py';OPEN_SHA='5a65b562b609e5bf948a0c4434ff611346c733a4ac2826a77a0b9f7c9d244a3d';OPEN_FREEZE='75afccbcf3c34518a845a7911b86097cb147c7d1';OPEN_TREE='3c51ef6a57be20feabbcba241f3c4dc1b1589d6c';OPEN_FOLDER_TREE='1330f6c245be270b01a1177fabb7f579f7562c64'
ROUTES={
 'share':('D09 actual TXT Files Share cold persistence with exact RC Metal runtime','.github/workflows/duo-share-txt-cold-rc-metal-d09.yml','Verify actual Files Share TXT cold persistence with exact RC Metal runtime [duo-share-txt-cold-rc-metal]','d09-share-txt-cold-rc-metal-'),
 'open':('D09 actual TXT OS Open With cold persistence original span and exact RC Metal runtime','.github/workflows/duo-os-open-txt-cold-span-rc-metal-d09.yml','Verify actual OS Open With TXT cold persistence strict original span and exact RC Metal runtime [duo-os-open-txt-cold-span-rc-metal]','d09-open-txt-cold-span-rc-metal-'),
}
FILES=('README.md','generate.py','setup.py','test_generate.py','test_setup.py')
PINS={
 PDF+'/setup.py':'ae9f907989edd960fd5f44ac6a423450f28be07eddbe9149250445a2de7ad3e9',
 PDF+'/test_setup.py':'5f07b3414cc8f1678eb258440b30254c9d7c6d9ead31fb90d729b3c8433eb718',
 'ci/duo-pose-metal-toolchain-draft/run.py':'337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05',
 'ci/duo-pose-metal-prefix-v5-draft/run.py':'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86',
 'ci/duo-pose-runtime-install-draft/run.py':'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',
 FOLDER+'/setup.py':'d78b999c2ca31e1b58e0c55eea6212e10f07e5db887ad69cfb621b226fde3d52',
 FOLDER+'/test_setup.py':'cc11ad844b790d8c7e165b16da84088bc0bfea435e97bee35dac50fce635a921',
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def entry(repo,ref,path):return git(repo,'ls-tree',ref,'--',path).decode().strip()
def blob(repo,ref,path):
 need(re.fullmatch(r'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(path),entry(repo,ref,path)) is not None,'unsafe pin '+path)
 return git(repo,'show',ref+':'+path)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact old anchor '+a[:80]);return s.replace(a,b)
def parse(text,start,end):
 a=text.index(start)+len(start);b=text.index(end,a)
 return text[a:b],a,b
def pinrows(text):
 raw,_,_=parse(text,"          cat > ../inputs <<'INPUTS'\n",'          INPUTS\n')
 rows=[x.strip().split('  ',1) for x in raw.splitlines()];need(all(re.fullmatch('[a-f0-9]{64}',h) for h,p in rows) and len(rows)==len({p for h,p in rows}),'strict old pin rows');return {p:h for h,p in rows}
def treerows(text):
 raw,_,_=parse(text,"          cat > ../trees <<'TREE_PINS'\n",'          TREE_PINS\n')
 rows=[x.strip().split('\t',1) for x in raw.splitlines()];need(len(rows)==len({p for h,p in rows}),'strict old tree rows');return {p:h for h,p in rows}
def prior(repo,parent,route):
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full exact parent')
 need(route in ROUTES and not entry(repo,parent,ROUTES[route][1]),'one-time new path absent')
 if route=='share':
  need(git(repo,'rev-parse',SHARE_ACT+'^{tree}').decode().strip()==SHARE_TREE and git(repo,'show','-s','--format=%P',SHARE_ACT).decode().strip()==SHARE_PARENT,'historical Share activation')
  raw=blob(repo,SHARE_ACT,SHARE_OLD);need(sha(raw)==SHARE_SHA and blob(repo,parent,SHARE_OLD)==raw,'historical Share workflow byte drift')
  need(not entry(repo,parent,'.github/workflows/duo-share-txt-cold-persistence-d09.yml'),'plain Share route exists')
  t=raw.decode();meta=('D09 actual TXT Files Share cold persistence with exact UUID cleanup and decoder preflight',SHARE_OLD,SHARE_MESSAGE,'d09-share-txt-cold-cleanup-decoder-')
  t=once(t,SHARE_PARENT,parent,3);t=once(t,'--depth=256','--depth=512');t=once(t,'test "$distance" -le 247','test "$distance" -le 503')
  refs={SHARE_ACT:SHARE_TREE};extra={SHARE_OLD:SHARE_SHA}
 else:
  need(git(repo,'rev-parse',OPEN_FREEZE+'^{tree}').decode().strip()==OPEN_TREE and entry(repo,parent,OPEN)=='040000 tree '+OPEN_FOLDER_TREE+'\t'+OPEN,'old Open source freeze')
  raw=blob(repo,parent,OPEN_GEN);need(sha(raw)==OPEN_SHA and raw==blob(repo,OPEN_FREEZE,OPEN_GEN),'old Open generator')
  m=types.ModuleType('old_open');m.__file__=str(Path(repo).resolve()/OPEN_GEN);exec(compile(raw,m.__file__,'exec'),m.__dict__)
  t=m.render(repo,parent);meta=(m.TITLE,m.WORKFLOW,m.MESSAGE,'d09-open-txt-cold-original-span-');refs={OPEN_FREEZE:OPEN_TREE};extra={}
 for path,h in pinrows(t).items():need(sha(blob(repo,parent,path))==h,'prior exact file '+path)
 for path,v in treerows(t).items():need(entry(repo,parent,path)==v+'\t'+path,'prior exact tree '+path)
 return t,meta,refs,extra
def inputs(repo,parent,route):
 t,meta,refs,extra=prior(repo,parent,route)
 need(git(repo,'rev-parse',PDF_FREEZE+'^{tree}').decode().strip()==PDF_TREE and entry(repo,parent,PDF)=='040000 tree '+PDF_FOLDER_TREE+'\t'+PDF,'exact common setup freeze')
 refs[PDF_FREEZE]=PDF_TREE
 trees=treerows(t);pins=pinrows(t);added={}
 additions={**PINS,**extra}
 rows=git(repo,'ls-tree',parent+':'+FOLDER).decode().splitlines()
 need(len(rows)==len(FILES) and all(x.startswith('100644 blob ') for x in rows) and sorted(x.split('\t')[1] for x in rows)==list(FILES),'exact new candidate inventory')
 for n in FILES:
  p=FOLDER+'/'+n
  if p not in additions:additions[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,FOLDER+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 for p,h in additions.items():
  need(sha(blob(repo,parent,p))==h,'exact new pin '+p)
  if p in pins:need(pins[p]==h,'conflicting inherited pin')
  else:pins[p]=h
 for p in (PDF,FOLDER)+tuple(x for x in additions if x.endswith('/run.py') or x==SHARE_OLD):
  need(p not in trees,'unexpected duplicate added tree')
  added[p]=entry(repo,parent,p).split('\t')[0];need(added[p].startswith(('040000 tree ','100644 blob ')),'added tree mode')
 return t,meta,refs,pins,trees,added
def ancestry(repo,parent,t,refs):
 line=next(x for x in t.splitlines() if 'for ancestor in ' in x);existing=line.split('for ancestor in ',1)[1].split('; do',1)[0].split()
 explicit=re.findall(r'git merge-base --is-ancestor ([a-f0-9]{40}) HEAD',t);allrefs=list(dict.fromkeys(existing+explicit+list(refs)))
 block=''
 for ref in allrefs:
  git(repo,'merge-base','--is-ancestor',ref,parent)
  n=int(git(repo,'rev-list','--count',ref+'..'+parent));need(n+2+8<=512,'bounded 512 history reserve')
  block+=f'          git cat-file -e {ref}^{{commit}}\n          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{n+1}"\n'
  if ref in refs:
   tree=refs[ref];need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact new predecessor source')
   block+=f'          test "$(git rev-parse {ref}^{{tree}})" = {tree}\n'
 return block,len(allrefs)
def transform(t,meta,route,pins,trees,added,block):
 title,path,msg,artifact=ROUTES[route]
 t=once(t,'name: '+meta[0],'name: '+title);t=once(t,meta[1],path,3);t=once(t,meta[2],msg);t=once(t,meta[3],artifact)
 a=t.index('          for ancestor in ');b=t.index('          done\n',a)+len('          done\n');t=t[:a]+block+t[b:]
 # Preserve old explicit source-freeze assertions, even when duplicated by counts.
 for start,end,rows,fmt in [("          cat > ../trees <<'TREE_PINS'\n",'          TREE_PINS\n',{**trees,**added},lambda p,h:h+'\t'+p),("          cat > ../inputs <<'INPUTS'\n",'          INPUTS\n',pins,lambda p,h:h+'  '+p)]:
  _,a,b=parse(t,start,end);t=t[:a]+''.join('          '+fmt(p,h)+'\n' for p,h in sorted(rows.items()))+t[b:]
 line=next(x for x in t.splitlines() if 'git ls-tree HEAD -- ' in x and '| LC_ALL=C sort -k4,4 | cmp - ../trees' in x)
 t=once(t,line,line.replace(' | LC_ALL',' '+' '.join(added)+' | LC_ALL'))
 stage='          phase=CANDIDATE\n';t=once(t,stage,'          python3 -I -B '+PDF+'/test_setup.py -q 3>&-\n          python3 -I -B '+FOLDER+'/test_setup.py -q 3>&-\n'+stage)
 start='          phase=TOOLCHAIN\n';end="          printf 'RUNTIME OK\\n' >&3\n";pre,tail=t.split(start,1);old,after=tail.split(end,1)
 need(old.count('c.metal()')==1 and old.count('-downloadPlatform')==1,'exact previous setup')
 t=pre+start+'          python3 -I -B '+FOLDER+"/setup.py toolchain 3>&-\n          printf 'TOOLCHAIN OK\\n' >&3\n          phase=RUNTIME\n          python3 -I -B "+FOLDER+'/setup.py runtime 3>&-\n'+end+after
 need('--depth=512' in t and 'timeout-minutes: 60' in t and 'duo-d09-root-273' in t and t.count('actions/upload-artifact@')==1 and t.count('age/age --encrypt')==1 and 'workflow_dispatch' not in t and 'HOST_HELP_ADJUNCT' not in t,'exact original route/cipher')
 return t
def render(repo,parent,route):
 t,meta,refs,pins,trees,added=inputs(repo,parent,route);block,_=ancestry(repo,parent,t,refs);return transform(t,meta,route,pins,trees,added,block)
def verify(repo,parent,head,route):
 _,path,msg,_=ROUTES[route]
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==msg,'exact direct route child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+path and entry(repo,head,path).startswith('100644 blob ') and blob(repo,head,path)==render(repo,parent,route).encode(),'exact one workflow bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--route',choices=tuple(ROUTES),required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head,a.route);print('ASSOCIATION RC METAL SCOPE ONLY OK')
 else:print(render(a.repo,a.parent,a.route),end='')
