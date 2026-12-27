"""Dormant exact B10 source preparation; no native invocation."""
import argparse,hashlib,io,json,re,subprocess as sp,tarfile
from pathlib import Path
FREEZE='73f118fd761b1503bc6a95afa05569e48b4c9db0';TREE='14c585c2da5ce53dbdde568a75c9984f4b27818c';FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
SCOPE=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
DIRS=('ci/b10-quiet-native-draft','ci/b10-closing-quiet-draft','ci/b10-cover-audit-draft')
CASE='DuoReaderUITests/B10QuietCoverUITests/testPhoneCoverQuietAndAnchor'
JACKET='DuoReader/ClosingJacket.swift';TEST='DuoReaderUITests/B10QuietCoverUITests.swift'
BEFORE='9717458bb842db7ceaeb6740cf5224a173c7ce6a2925898149601793d2839abb'
PATCHES=((DIRS[1]+'/closing-quiet.patch','aa2b43b2c666d03442f687854adddaecc07312e0398b50267bb38d82783875ad','6c8e95807781a5d35fe876f9aede4f5ba95b4f781c62d817973162157c4960d7'),(DIRS[2]+'/cover-audit.patch','a86eda9b455839051e8162c5559e325d57a64d57c776c2418c257d11acbf81c5','dfd7dda70406c6af86e1821cf5cf02f8284029be26197be8b4838a9dd7aa1d13'))
TEST_SHA='7cc1407b1b27d142fb66f435760a1c878983a201ad4e528c905a2aa0f7bbf8b9'
MAP='03c0d41f1d6c3c8f6a7f216e667adf2ea76ceacebd32f0299bc998970761eaf2';FULL='479d064fd7732999ddef1e289dfc52b1c104000bd0e4956e310746098c0b9e03';ORIGINAL='d91097cfd68920604fe813a1b3b94d04522522122fd36ca1dae5ac0f74c4ea30'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def mapsha(obj):return sha(canon(obj))
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def pinned(repo,ref,n,h):
    path=repo/n;raw=path.read_bytes()
    need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and sha(raw)==h and git(repo,'show',ref+':'+n)==raw,'exact input '+n)
    return raw
def apply(raw,patch,reverse=False):
    lines=raw.splitlines(True);offset=0;text=patch.decode('utf8').splitlines(True)
    need(text[:3]==['diff --git a/'+JACKET+' b/'+JACKET+'\n','--- a/'+JACKET+'\n','+++ b/'+JACKET+'\n'],'one exact patch path')
    starts=[i for i,x in enumerate(text) if x.startswith('@@ ')]
    need(starts and starts[0]==3,'patch hunk inventory')
    for i,j in zip(starts,starts[1:]+[len(text)]):
        m=re.fullmatch(r'@@ -(\d+),(\d+) \+(\d+),(\d+) @@[^\n]*\n',text[i]);need(m,'patch hunk header')
        x,n,y,k=map(int,m.groups());a=[];b=[]
        for line in text[i+1:j]:
            need(line and line[0] in ' +-','patch row')
            if line[0] in ' -':a.append(line[1:].encode())
            if line[0] in ' +':b.append(line[1:].encode())
        need(len(a)==n and len(b)==k,'hunk lengths')
        if reverse:x,y,a,b=y,x,b,a
        loc=x-1+offset;need(loc>=0 and lines[loc:loc+len(a)]==a,'exact hunk preimage');lines[loc:loc+len(a)]=b;offset+=len(b)-len(a)
    return b''.join(lines)
def render(repo,ref):
    repo=Path(repo).resolve();need(re.fullmatch('[0-9a-f]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact HEAD')
    need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact frozen tree');git(repo,'merge-base','--is-ancestor',FREEZE,ref)
    need(not git(repo,'diff','--name-only',FORMAL,ref,'--',*SCOPE) and not git(repo,'status','--porcelain','--',*SCOPE,*DIRS),'formal source drift')
    for d in DIRS:need(git(repo,'ls-tree','-r',ref,'--',d)==git(repo,'ls-tree','-r',FREEZE,'--',d),'frozen source dir drift')
    rows={}
    with tarfile.open(fileobj=io.BytesIO(git(repo,'archive','--format=tar',ref,*SCOPE)),mode='r:') as t:
        for item in t:
            n=Path(item.name);need(not n.is_absolute() and '..' not in n.parts and n.parts[0] in SCOPE,'unsafe archive')
            if item.isdir():continue
            need(item.isfile() and item.name not in rows and 0<=item.size<=32<<20,'unsafe archive member');rows[item.name]=t.extractfile(item).read()
    need(len(rows)==122 and mapsha({n:sha(v) for n,v in rows.items()})==ORIGINAL,'exact formal source inventory')
    original=rows[JACKET];need(sha(original)==BEFORE,'formal jacket')
    raw=original;patches=[]
    for n,h,post in PATCHES:
        p=pinned(repo,ref,n,h);raw=apply(raw,p);need(sha(raw)==post,'exact jacket postimage');patches.append(p)
    reverse=raw
    for p in reversed(patches):reverse=apply(reverse,p,True)
    need(reverse==original and TEST not in rows,'roundtrip/fixture collision')
    rows[JACKET]=raw;rows[TEST]=pinned(repo,ref,DIRS[0]+'/'+Path(TEST).name,TEST_SHA)
    changed={n:sha(rows[n]) for n in (JACKET,TEST)}
    all_hashes={n:sha(v) for n,v in rows.items()}
    need(mapsha(changed)==MAP and len(rows)==123 and mapsha(all_hashes)==FULL,'exact native source map')
    return rows,dict(case=CASE,changed=changed,mapSHA256=MAP,allSourceSHA256=FULL)
def prepare(repo,ref,out):
    repo,out=map(lambda x:Path(x).resolve(),(repo,out))
    need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint source output')
    rows,manifest=render(repo,ref);out.mkdir(mode=0o700)
    for n,raw in rows.items():
        p=out/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
        p.chmod(0o644)
    return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);a=p.parse_args()
    print(canon(render(a.repo,a.ref)[1]).decode())
