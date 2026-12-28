"""Distinct E02 quote-layout V4 exact outer; no activation on import."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
ACT='406cd2e99aff789542d18d619f0578a1ef4df528';ACT_TREE='ce9fcf8b02184f2f6a74ebc2cf8856579077fe50';ACT_PARENT='6db03c5104090a8be62c8762082ec9a9f1f5580f'
OLD='.github/workflows/duo-e02-continuous-canvas-ordinary-phone-note-ax-v3.yml';OLD_SHA='7a0249a728a2a41150f190f39d2e07c8750b70080f329023b1468985b77ec645'
OLD_MESSAGE='Observe E02 ordinary phone passive note AX rejection without changing original gates [duo-e02-ordinary-phone-note-ax-v3]'
SRC='ci/e02-note-quote-layout-draft';SRC_REF='a32790b9f188f9d18c904dfa74759b944a88c8f1';SRC_TREE='2cfffcc6d04fd680c0fb43a8da68874a73d63cac'
DIR='ci/e02-note-quote-layout-native-draft';FREEZE='56aba33502e9e4bdaa2263f88c745a132f88cf39';TREE='3420f8472c1a0f9a26814bc724a51daecf80be98'
OWN='ci/e02-note-quote-layout-outer-draft';FILES=('README.md','generate.py','test_generate.py')
NEW='.github/workflows/duo-e02-continuous-canvas-ordinary-phone-quote-layout-v4.yml'
MESSAGE='Verify E02 ordinary phone quote layout and original editor interaction [duo-e02-ordinary-phone-quote-layout-v4]'
DEPTH=1024
PINS={OLD:OLD_SHA,
SRC+'/README.md':'ccd05b3472b695af8eb810eb58eb0288daa1beb686d8b8b8794f0aeb76ed4b64',
SRC+'/check.py':'2bf5e787c4c62324042b25b7e312b9df5cf5b3a8a539267d088f0896ba0d0406',
SRC+'/test_check.py':'de6d30ffa2b6aa047a54430bb3b150a8a4197514d1ecef33341451bc580881da',
DIR+'/README.md':'f54c339ab9d56d6c2cab5732839aedb73a4e8fb70bb5fa73fd63f773f6b97ba4',
DIR+'/adapter.py':'8dfe0578d16754292e981f0c2a689940a568e8f964bc5ab66d7982bffab7582e',
DIR+'/test_adapter.py':'36eb85d193714bd7803bcb9dd985bcf65cbad2d4c235491aecb4cacc7326ffdf'}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*args,data=None):return sp.check_output(['git','--no-replace-objects',*args],input=data,timeout=120)
def tree(ref):
    out={}
    for row in git('ls-tree','-r','-t','-z',ref).split(b'\0'):
        if not row:continue
        raw,p=row.split(b'\t',1);out[p.decode()]=row.decode()
    return out
def entry(inv,p):
    row=inv.get(p,'');need(re.fullmatch(r'(?:100(?:644|755) blob|040000 tree) [a-f0-9]{40}\t'+re.escape(p),row) is not None,'exact regular tree entry '+p);return row
def blob(inv,p):
    row=entry(inv,p);need(row.startswith('100'),'regular immutable blob '+p);return git('cat-file','blob',row.split()[2])
def hashes(inventory,pins):
    # Read exact distinct object bytes in a single bounded Git batch; no
    # reliance on worktree, path string approximation or external network.
    ids={p:entry(inventory,p).split()[2] for p in pins}
    need(all(entry(inventory,p).startswith('100') for p in pins),'exact regular SHA input')
    oids=sorted(set(ids.values()));raw=git('cat-file','--batch',data=('\n'.join(oids)+'\n').encode());pos=0;digests={}
    for oid in oids:
        end=raw.find(b'\n',pos);need(end>=0,'complete git batch header');header=raw[pos:end].split();need(len(header)==3 and header[:2]==[oid.encode(),b'blob'],'exact git batch object')
        size=int(header[2]);start=end+1;stop=start+size;need(0<=size<=16<<20 and stop<len(raw) and raw[stop:stop+1]==b'\n','bounded complete git blob');digests[oid]=sha(raw[start:stop]);pos=stop+1
    need(pos==len(raw),'exact git batch tail');return {p:digests[oid] for p,oid in ids.items()}
def once(text,a,b,n=1):
    need(text.count(a)==n,'exact template anchor '+a[:70]);return text.replace(a,b)
def split(text,a,b):
    need(text.count(a)==text.count(b)==1,'exact template block');start=text.index(a)+len(a);stop=text.index(b,start);return text[:start],text[start:stop],text[stop:]
def reserve(distance):
    need(type(distance) is int and distance>=0 and distance+1+8<DEPTH,'bounded activation reserve')
def render(parent):
    need(re.fullmatch('[a-f0-9]{40}',parent) and git('rev-parse',parent).decode().strip()==parent,'exact parent')
    need(git('rev-parse','--is-shallow-repository').strip()==b'false','complete preparation history')
    need(not git('ls-tree',parent,'--',NEW) and not git('log','--format=%H',FREEZE+'..'+parent,'--',NEW),'distinct workflow not consumed')
    need(not git('diff','--name-only','1cede001a6f0767e31b81f4980e47b206ff31c60',parent,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'unchanged formal product')
    refs={ACT:ACT_TREE,SRC_REF:SRC_TREE,FREEZE:TREE}
    for r,t in refs.items():
        need(git('rev-parse',r+'^{tree}').decode().strip()==t,'exact frozen tree');git('merge-base','--is-ancestor',r,parent)
    need(git('show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git('show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git('diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact actual V3 activation')
    old=tree(ACT);current=tree(parent);src=tree(SRC_REF);frozen=tree(FREEZE)
    raw=blob(old,OLD);need(sha(raw)==OLD_SHA and entry(old,OLD)==entry(current,OLD) and not git('log','--format=%H',ACT+'..'+parent,'--',OLD),'exact old workflow bytes')
    text=raw.decode();values={}
    pat=re.compile(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$')
    def count(match):
        r,n=match.groups();need(r not in values and int(n)==int(git('rev-list','--count',r+'..'+ACT)),'exact actual ancestor count');git('merge-base','--is-ancestor',r,parent)
        values[r]=int(git('rev-list','--count',r+'..'+parent))+1;return f'          test "$(git rev-list --count {r}..HEAD)" = "{values[r]}"'
    text=pat.sub(count,text);need(len(values)==36,'all actual V3 ancestor counts')
    extra=''
    for r,t in refs.items():
        need(r not in values,'distinct added source ancestor');values[r]=int(git('rev-list','--count',r+'..'+parent))+1
        extra+=f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{values[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
    reserve(max(values.values())-1)
    text=once(text,OLD,NEW,3);text=once(text,OLD_MESSAGE,MESSAGE,2);text=once(text,ACT_PARENT,parent,2)
    text=once(text,'name: E02 actual ordinary-phone passive note AX rejection V3','name: E02 actual ordinary-phone preliminary quote layout V4')
    a="          cat > ../trees <<'TREE_PINS'\n";b='          TREE_PINS\n';pre,body,post=split(text,a,b);rows={}
    for line in body.splitlines():
        row=line.strip();p=row.split('\t',1)[1];need(p not in rows and row==entry(old,p)==entry(current,p),'exact historical tree row '+p);rows[p]=row
    need(len(rows)==218,'all prior V3 tree rows')
    for p,h in PINS.items():
        fr=old if p==OLD else src if p.startswith(SRC+'/') else frozen
        need(entry(fr,p)==entry(current,p),'exact frozen new input '+p);rows[p]=entry(current,p)
    for p,fr in ((SRC,src),(DIR,frozen)):
        need(entry(fr,p)==entry(current,p),'exact frozen support directory');rows[p]=entry(current,p)
    own=[p for p in current if p.startswith(OWN+'/')];need(set(own)=={OWN+'/'+n for n in FILES} and blob(current,OWN+'/generate.py')==Path(__file__).read_bytes(),'exact tracked outer inventory')
    for p in own+[OWN]:need(p not in rows,'unique outer tree entry');rows[p]=entry(current,p)
    need(len(rows)==231,'exact extended tree scope')
    line=post.splitlines()[1];need(line.startswith('          for p in ') and line.endswith(' | LC_ALL=C sort -k4,4 | cmp - ../trees'),'exact tree replay')
    text=pre[:-len(a)]+extra+a+''.join('          '+rows[p]+'\n' for p in sorted(rows))+post
    text=once(text,line,'          for p in '+' '.join(sorted(rows))+'; do git ls-tree HEAD -- "$p"; done | LC_ALL=C sort -k4,4 | cmp - ../trees')
    a="          cat > ../inputs <<'INPUTS'\n";b='          INPUTS\n';pre,body,post=split(text,a,b);pins={}
    for line in body.splitlines():
        m=re.fullmatch('          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None,'exact old SHA syntax');h,p=m.groups()
        need(p not in pins and entry(old,p)==entry(current,p),'exact old SHA path');pins[p]=h
    need(len(pins)==198,'all prior V3 SHA pins')
    for p,h in PINS.items():need(p not in pins or pins[p]==h,'conflicting new input pin');pins[p]=h
    for p in own:need(p not in pins,'unique outer SHA path');pins[p]=sha(blob(current,p))
    need(len(pins)==208 and hashes(current,pins)==pins,'all extended exact SHA pins')
    text=pre+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+post
    for x,y in (('e02ordinaryaxv3-native.','e02quotelayoutv4-native.'),('e02ordinaryaxv3-transfer-','e02quotelayoutv4-transfer-'),('e02ordinaryaxv3-failed-','e02quotelayoutv4-failed-'),('name: e02-continuous-canvas-ordinary-note-ax-v3-','name: e02-continuous-canvas-ordinary-quote-layout-v4-'),('E02 ORDINARY PHONE CIPHERTEXT','E02 QUOTE LAYOUT V4 CIPHERTEXT'),('E02 ORDINARY PHONE NATIVE OUTCOME','E02 QUOTE LAYOUT V4 NATIVE OUTCOME')):
        need(x in text,'exact run marker');text=text.replace(x,y)
    text=once(text,'          run_regression CLEAN git-status ',f'          run_regression E02-QUOTE-LAYOUT-SOURCE {SRC}/test_check.py python3 -B {SRC}/test_check.py "$PWD" -q\n          run_regression E02-QUOTE-LAYOUT-RECEIPT {DIR}/test_adapter.py python3 -B {DIR}/test_adapter.py "$PWD" "$GITHUB_SHA" -q\n          run_regression CLEAN git-status ')
    text=once(text,'python3 -I -B ci/e02-note-ax-native-draft/adapter.py shell',f'python3 -I -B {DIR}/adapter.py shell',2)
    need(text.count('bash "$temp/e02v2-run.sh" "$GITHUB_SHA"')==1 and text.count('bash "$temp/e02v2-seal.sh"')==1 and text.count('actions/upload-artifact@')==1 and text.count('--depth=1024')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text,'exact native-only scope')
    return text,pins,values
def verify(parent,head):
    text,_,_=render(parent)
    need(re.fullmatch('[a-f0-9]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent,'exact direct child')
    need(git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'exact trigger/path')
    inv=tree(head);need(entry(inv,NEW).startswith('100644 blob ') and blob(inv,NEW)==text.encode(),'exact child bytes/mode')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');x=p.parse_args()
    if x.verify_head:
        need(x.out is None,'one mode');verify(x.parent,x.verify_head);print('E02_QUOTE_LAYOUT_V4_WORKFLOW_SCOPE_ONLY_OK')
    else:
        need(x.out is not None,'outside output');t,pins,values=render(x.parent);out=x.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve();need(out!=repo and repo not in out.parents,'outside checkout')
        dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('x') as f:f.write(t)
        print('E02_QUOTE_LAYOUT_V4',len(pins),max(values.values()),sha(t.encode()),MESSAGE)
