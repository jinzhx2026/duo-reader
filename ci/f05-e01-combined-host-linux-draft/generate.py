"""Dormant exact combined F05/E01 host Linux successor, no activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f05-e01-combined-host-linux-draft';FILES=('README.md','prepare.py','generate.py','test_wiring.py')
ACT='c4bd3cedcb1415eb394066edd71bcbba2d9ba100';TREE='cf265d51c9e6b14e0b5bb2902e3b4674b8830e68';PARENT='b31bd36cf1a64e87e3eab7d876c73055c413c59e'
OLD='.github/workflows/duo-f05-sibling-title-linux-v1.yml';OLD_SHA='cede1cee231599ac8fc61e74772a10c67699b76226936cfcb850df86636a8ad7'
OM='Test exact F05 same-key sibling title guard on Linux [duo-f05-sibling-title-linux-v1]'
NEW='.github/workflows/duo-f05-e01-combined-host-linux-v1.yml';MESSAGE='Revalidate exact F05 host with E01 ReadingRecord on Linux [duo-f05-e01-combined-host-linux-v1]'
E01='33f9bff5b77ac5cd9db761cfde4c9de8b4317582';ETREE='5960506dbd51f582f677b69c308256ce2191443b';COMPOSE='8c8be958b8452c831d737a228fca07caa0ad0273';CTREE='62fca5a22ecc85db3649de76921f64963ace2c0a'
E='ci/e01-imported-note-integrity-draft';C='ci/e01-f05-selected-composition-draft'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';OLD_DEPTH='de2f9c57f752ec1bc0b961b2becc6a8107b866e5';PROD=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
MARKER='F05 E01 COMBINED CLOSURE LINUX';DEPTH=1024
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,n):return git(repo,'ls-tree','-z',ref,'--',n)
def blob(repo,ref,n):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(n.encode())+rb'\0',row(repo,ref,n)),'exact regular source '+n);return git(repo,'show',ref+':'+n)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact prior anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false' and git(repo,'rev-parse',parent).decode().strip()==parent,'exact complete parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW) and not git(repo,'diff','--name-only',FORMAL,parent,'--',*PROD),'exact prior unchanged/formal')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OM and git(repo,'diff','--no-renames','--name-status',PARENT,ACT).decode().strip()=='A\t'+OLD,'exact previous actual activation')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact actual workflow')
 text=raw.decode();pins={}
 for h,n in re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',text,re.M):
  need(n not in pins and sha(blob(repo,ACT,n))==sha(blob(repo,parent,n))==h,'exact original dependency');pins[n]=h
 need(len(pins)==183,'exact old source pins');pins[OLD]=OLD_SHA
 counts={r:int(n) for r,n in re.findall(r'^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',text,re.M)}
 trees=dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([0-9a-f]{40})"$',text,re.M))
 need(len(counts)==34 and len(trees)==14 and OLD_DEPTH in counts,'exact old ancestry')
 for r,n in counts.items():need(int(git(repo,'rev-list','--count',r+'..'+ACT))==n,'exact old history count')
 trees.update({ACT:TREE,E01:ETREE,COMPOSE:CTREE})
 for r in sorted(set(counts)|set(trees)):
  git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 for r,t in trees.items():need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact ancestor tree')
 need(len(counts)==37 and max(counts.values())+8<DEPTH and max(counts.values())>=512,'exact depth reserve/512 insufficient')
 for folder,r in ((E,E01),(C,COMPOSE)):
  need(row(repo,parent,folder)==row(repo,r,folder),'exact frozen source package')
  for n in git(repo,'ls-tree','-r','--name-only',r,'--',folder).decode().splitlines():
   h=sha(blob(repo,r,n));need(n not in pins and sha(blob(repo,parent,n))==h,'exact additional source');pins[n]=h
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact new package')
 for n in own:
  b=blob(repo,parent,n);need(n not in pins and (repo/n).read_bytes()==b,'exact own source bytes');pins[n]=sha(b)
 need(len(pins)==198,'exact total source inventory')
 text=once(text,OLD,NEW,2);text=once(text,OM,MESSAGE,2);text=once(text,PARENT,parent,2)
 text=once(text,'name: Exact F05 same-key sibling title pure Swift Linux','name: Exact F05 host with E01 ReadingRecord pure Swift Linux')
 text=text.replace('F05 SIBLING TITLE LINUX',MARKER).replace('f05-sibling.XXXXXXXX','f05-e01-combined.XXXXXXXX')
 start=text.index('          git merge-base --is-ancestor ');end=text.index("          printf '"+MARKER+" INPUTS OK",start)
 body=''.join(f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in sorted(counts))+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in sorted(trees.items()))
 body+='          git diff --quiet "$formal" HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 for n in ('ci',*PROD):body+=f'          test "$(git rev-parse HEAD:{n})" = "{git(repo,"rev-parse",parent+":"+n).decode().strip()}"\n'
 body+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {n}\n' for n,h in sorted(pins.items()))+"          END\n          sha256sum -c ../inputs\n"
 oldguards=raw.decode().split('          sha256sum -c ../inputs\n',1)[1].split('          mkdir "$tmp/isolated"',1)[0]
 body+=oldguards
 body+=''.join(f'          git ls-tree -r HEAD -- {f} | cmp - <(git ls-tree -r {r} -- {f})\n' for f,r in ((E,E01),(C,COMPOSE)))
 body+=f'''          test -z "$(find {E} {C} {DIR} -type l -print)"
          mkdir "$tmp/isolated"
          export TMPDIR="$tmp" PYTHONDONTWRITEBYTECODE=1
          python3 -I -B {DIR}/prepare.py --repo "$PWD" --ref "$GITHUB_SHA" --out "$tmp/isolated" 3>&-
          test -z "$(git status --short --untracked-files=all)"
'''
 text=text[:start]+body+text[end:]
 need(text.count('swiftc')==1 and 'actions/' not in text and 'secrets.' not in text and 'workflow_dispatch' not in text and 'timeout-minutes: 5' in text and 'duo-f04-independent-host-273' in text and 'cancel-in-progress: false' in text,'one exact safe free Linux host')
 return text,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head).decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact single workflow scope')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F05_E01_COMBINED_HOST_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
