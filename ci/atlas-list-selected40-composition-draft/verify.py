"""Dormant ordered Atlas list identity projection onto exact selected40 StarAtlas."""
import argparse,difflib,hashlib,json,re,subprocess as sp,types
from pathlib import Path
AUDIT='e5f5e04e03ebf2eb2311eed364a547cf1e41f0ff';TREE='30ffdc6a32eda0b93a25e12347b44285621401fa'
STAR='DuoReader/StarAtlas.swift';LOCAL='ci/local-model-consent-draft/local-model-consent.patch'
ROUTE='ci/e05-f05-composition-draft/composition.patch';MANIFEST='ci/e01-f05-selected-composition-draft/manifest.json'
LIST='ci/atlas-list-source-identity-draft/verify.py'
PINS={LOCAL:'c234caa6e90abae91de88b19ab87b6601e315dd009c938d48b97bd788da1a537',ROUTE:'34399ae3cc24dc9821a5e59b081c97b181263a4522fca8e6fba281af2867f958',MANIFEST:'f922b461c8a330a8cf6b1f7e1948921d0ac10aa2cb47c715b51830740e327f6a',LIST:'4d49d71e043a48ef83bfbf1a30af420923df41b7eb9ba1a56640d5e9264bff09',STAR:'692f39746d0020579e37537b833c1c35ea4478bb5d2cd36cc0acb68368393d13'}
LOCAL_POST='a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9'
PRE='a783338bd893861c1df7ac42bdf47c90023ac0cea47325abc50ed191eb7c7386'
POST='db92e54f4b3d023e718e788d52484e104e96f55cae66d3d293bd25b5cf68ea91'
OLD_MAP={'fullMap':(133,'11f45eea2d9c080790e039de4f173149e2a1afed591da746c458e4339ffdbdab'),'focusMap':(40,'625100f2dc19be2d6d514a00f616f3de476f670f3c1c91d99941939020365a3e')}
NEW_MAP={'fullMap':'4c45591f93e05a314f756712033a8d27d2bf37cec91c0c6e71e68b636da3d436','focusMap':'94ca051b66fc72c460ce5d57b6df96ee4ff2f45b06cc114d8a91aa769e20abdc'}
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,p):
    b=git(repo,'show',ref+':'+p)
    need(b==git(repo,'show',AUDIT+':'+p) and sha(b)==PINS[p],'exact source '+p)
    return b
def apply(t,changes,reverse=False):
    for a,b in (reversed(changes) if reverse else changes):
        if reverse:a,b=b,a
        need(bool(a) and bool(b) and t.count(a)==1,'unique exact source hunk')
        t=t.replace(a,b,1)
    return t
def star_patch(raw):
    s=raw.decode()
    m='diff --git a/'+STAR+' b/'+STAR+'\n'
    need(s.count(m)==1,'exact StarAtlas patch section')
    section=s.split(m,1)[1].split('\ndiff --git ',1)[0]
    hunks=re.split(r'^@@ [^\n]+\n',section,flags=re.M)[1:]
    return [(''.join(x[1:] for x in h.splitlines(True) if x[:1] in (' ','-')),
             ''.join(x[1:] for x in h.splitlines(True) if x[:1] in (' ','+'))) for h in hunks]
def delta(old,new):
    x=old.splitlines(True);y=new.splitlines(True);out=[]
    for g in difflib.SequenceMatcher(None,x,y,autojunk=False).get_grouped_opcodes(3):
        out.append((''.join(x[g[0][1]:g[-1][2]]),''.join(y[g[0][3]:g[-1][4]])))
    return out
def compose(formal,independent,local,route):
    need(sha(formal.encode())==PINS[STAR] and sha(independent.encode())=='03f759254c35fbaa19afeafc1514a641f216fd6702733b71a550c33209f2a08b','exact source previews')
    need(len(local)==1 and len(route)==7,'exact established StarAtlas hunks')
    mid=apply(formal,local);need(sha(mid.encode())==LOCAL_POST,'exact prior observed-comparison source')
    pre=apply(mid,route);need(sha(pre.encode())==PRE,'exact selected40 StarAtlas')
    d=delta(formal,independent);need(len(d)==8 and apply(formal,d)==independent,'exact independent list/gate/pair hunks')
    out=apply(pre,d)
    need(out==apply(apply(independent,local),route) and sha(out.encode())==POST,'both exact ordered compositions')
    need(apply(out,d,True)==pre and apply(apply(out,route,True),local,True)==independent,'both exact inverse compositions')
    need(apply(apply(pre,route,True),local,True)==formal and apply(independent,d,True)==formal,'exact formal inverse')
    return pre,out,d
def derive(repo,ref=AUDIT):
    need(git(repo,'rev-parse',AUDIT+'^{tree}').decode().strip()==TREE,'exact audited tree')
    git(repo,'merge-base','--is-ancestor',AUDIT,ref)
    m=types.ModuleType('exact_atlas_list');exec(compile(exact(repo,ref,LIST),LIST,'exec'),m.__dict__)
    formal=exact(repo,ref,STAR).decode()
    # The prior immutable list checker independently verifies its formal, K2 and paired inputs.
    independent=m.transform(m.base(repo))
    pre,out,d=compose(formal,independent,star_patch(exact(repo,ref,LOCAL)),star_patch(exact(repo,ref,ROUTE)))
    manifest=json.loads(exact(repo,ref,MANIFEST));changed={}
    for k,(count,old) in OLD_MAP.items():
        oldmap=manifest[k]
        need(len(oldmap)==count and mapsha(oldmap)==old and oldmap[STAR]==PRE,'exact previous selected40 map '+k)
        newmap={**oldmap,STAR:POST}
        need(set(newmap)==set(oldmap) and {p for p in newmap if newmap[p]!=oldmap[p]}=={STAR} and mapsha(newmap)==NEW_MAP[k],'exact one-path map projection '+k)
        changed[k]=newmap
    return pre,out,d,changed
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--ref',default=AUDIT);a=p.parse_args()
    pre,out,d,maps=derive(a.repo,a.ref)
    print(json.dumps({'scope':'one StarAtlas source-only projection, not full compile','before':sha(pre.encode()),'after':sha(out.encode()),'hunks':len(d),'maps':{k:mapsha(v) for k,v in maps.items()}},sort_keys=True))
