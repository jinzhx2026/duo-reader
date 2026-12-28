"""D07 dependencies onto current C/D06+Atlas selected40; exact local source/map projection only."""
import argparse,hashlib,json,re,subprocess as sp,sys,types
from pathlib import Path
AUDIT='83bb5b435c5c90bf2bf887fdf123c6ce70adc219';TREE='99a727c3a50156600244b4fcf7b2ed3afbc20ba7'
CURRENT='db644a06dedb078336ba849e935ae40bf8992278';CTREE='34ff812e516ff1fe6450263e4c7b5897e59b7363'
D='ci/d07-hidden-provider-publication-draft/verify.py'
AV='ci/atlas-list-selected40-composition-draft/verify.py'
AC='ci/atlas-list-selected40-composition-draft/current_projection.py'
PINS={D:'50dc7b14a5372b7c764ca51fbc28f2e4838e8642064487a1d239a780e063c462',
      AV:'a1ea2430635b2791197eaa4ce4f75750f08a4aa8b8c4712220ad422f9ad10c04',
      AC:'873aa293450bdebd0fb7085a981c0836b6e393bca4e5619273f3a61c40ec6f0a'}
P='DuoReader/CollectionStore.swift';H='DuoReader/ArchiveFileCheck.swift'
R='DuoReader/ArchiveRecoveryPlan.swift';S='DuoReader/SourcePolicy.swift';G='DuoReader/GroupEditor.swift';L='DuoReader/ReadingLamp.swift'
OLD={P:'cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41',H:'da16708792f6deaa9a0f917ca13d86b0f911ea8850e9bb34274e5c304f75fbbd'}
NEW={P:'44f935ea42dae7f4076f14d0bed0731ee40c9a457a7d1ef4e33a71ec1603f63d',H:'f075c02438678f92e8083c7354aace28452095b7a2ec723622a81a50548e4777'}
SUPPORT={R:'e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f',S:'cc0c16765d4cb26b264077590f8df2bc6615cbe1899c3704817061341ac620b2',G:'e2d7f3d432bae2c884aa520f91976dcefa7401cf42fe6e082557233073298a37',L:'d23ee8a9a0c5a6ae8581b80b2952432dcd0cd0d2b04e474c3798e0daf4bcf6e6'}
MAPS={'focusMap':(40,'72e42a6dd9ec91be7354a6fd3a57eb2405280ad3462eb0208c2583e276e87254','bd2f18c3ca60f4d80231f68e6a52985ece90c0ab2ae50070873821f07f292a8d'),
      'fullMap':(133,'e29dde37c86346cc4f14a21480d3d514a8306d63f1d8ac76aef5184990845116','228664624b52208484fdd8ce29e903569a2f4d07966cc2d3406e22e789b3f906')}
D10='ci/archive-transaction-draft/archive-transaction.patch';D102='ci/archive-transaction-followup-draft/archive-recovery-followup.patch'
FIRST='ci/d04-first-import-collision-draft/first-import-collision.patch'
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def need(x,msg):
    if not x:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def read(repo,ref,p):
    raw=git(repo,'show',ref+':'+p)
    need(raw==git(repo,'show',AUDIT+':'+p),'exact audited input '+p)
    if p in PINS:need(sha(raw)==PINS[p],'immutable predecessor '+p)
    return raw
def module(repo,ref,p,name):
    m=types.ModuleType(name);exec(compile(read(repo,ref,p),p,'exec'),m.__dict__);return m
def hunks(raw,p,created=False):
    pref=b'--- '+(b'/dev/null' if created else b'a/'+p.encode())+b'\n+++ b/'+p.encode()+b'\n'
    need(raw.count(pref)==1,'exact path patch '+p)
    a=re.split(br'^(?:diff --git |--- a/)',raw.split(pref,1)[1],flags=re.M)[0]
    sections=re.split(br'^@@ [^\n]+\n',a,flags=re.M)[1:]
    need(sections,'exact patch hunk count')
    return [(b''.join(l[1:] for l in h.splitlines(True) if l[:1] in (b' ',b'-')),
             b''.join(l[1:] for l in h.splitlines(True) if l[:1] in (b' ',b'+'))) for h in sections]
def apply(t,hs,reverse=False):
    for a,b in (reversed(hs) if reverse else hs):
        if reverse:a,b=b,a
        if not a:
            need(t==b'','new file only');t=b
        else:
            need(t.count(a)==1,'unique exact patch context');t=t.replace(a,b,1)
    return t
def chain(repo,ref,p,steps,created=False):
    t=b'' if created else read(repo,ref,p)
    for i,(patch,want) in enumerate(steps):
        hs=hunks(read(repo,ref,patch),p,created and i==0)
        out=apply(t,hs);need(sha(out)==want,'exact postimage '+patch)
        need(apply(out,hs,True)==t,'exact inverse '+patch);t=out
    return t
def source_rows(repo,ref):
    d=module(repo,ref,D,'exact_d07')
    # All six earlier CollectionStore layers are already selected40; reconstruct
    # independently before applying only the later three dependency patches.
    p=read(repo,ref,P).decode()
    for patch,want in d.STEPS[:6]:
        p=d.patch(p,read(repo,ref,patch).decode());need(d.sha(p)==want,'exact old selected40 layer')
    need(d.sha(p)==OLD[P],'selected40 actual CollectionStore')
    pre=p.encode();later=d.STEPS[6:]
    expected_scopes=({P},{P},{P,H})
    for (patch,want),scope in zip(later,expected_scopes):
        raw=read(repo,ref,patch)
        actual={a.decode() for a in re.findall(br'^diff --git a/(\S+) b/\1$',raw,flags=re.M)}
        need(actual==scope,'complete dependency patch scope '+patch)
        hs=hunks(raw,P);out=apply(p.encode(),hs)
        need(sha(out)==want and apply(out,hs,True)==p.encode(),'exact later CollectionStore and inverse')
        p=out.decode()
    need(p==d.base(repo),'exact nine-layer D07 prerequisite')
    final=d.transform(p).encode();need(sha(final)==NEW[P],'exact D07 output')
    h0=chain(repo,ref,H,[(D10,'3ef0efb83912ff0f6d561bca55cf38ae7f675434bf4806a59066579961c132e7'),(D102,OLD[H])],True)
    h1=apply(h0,hunks(read(repo,ref,FIRST),H))
    need(sha(h1)==NEW[H] and apply(h1,hunks(read(repo,ref,FIRST),H),True)==h0,'exact helper postimage and inverse')
    def code(b):return b'\n'.join(x for x in b.splitlines() if not x.lstrip().startswith(b'//'))
    need(code(h0)==code(h1),'helper delta is comment only; never omit changed hash')
    r=chain(repo,ref,R,[(D102,SUPPORT[R])],True)
    g=chain(repo,ref,G,[('ci/group-draft-d05/group-draft.patch','b8f701615d7428cfab6754f8ef4e0bb3aa3bc37119fb865c6204254719a8cf8c'),('ci/store-download-draft/download-lifecycle.patch',SUPPORT[G])])
    s=chain(repo,ref,S,[
        ('ci/source-policy-route-draft/route.patch','cc81fe1e9f6dce4cb98c1c459d8978f8ae31b1a25d0b9ed02eff87546c1e9c1d'),
        ('ci/store-download-draft/download-lifecycle.patch','6e7e10c11e4f32899ec2fe84499bc66aa0ed92dd232299cd34b9ec80d2ab16d1'),
        ('ci/d07-url-followup/admission-key.patch','698ebe5473d766944066d0341beddca434552353da2c76d1d6d102ad76de3c5a'),
        ('ci/d07-capability-followup/filesystem-key.patch','c1f1f8463ee545b8435d58394fc1d5d6bba4d92ca4527f5b8535f340da7637d4'),
        ('ci/d07-directory-entry-followup/directory-entry.patch','e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae'),
        ('ci/d06-current-authorization-draft/authorization-projection.patch','f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d'),
        ('ci/d06-authorized-language-fallback-draft/language-current-fix.patch',SUPPORT[S])])
    l=chain(repo,ref,L,[('ci/audio-session-intent-draft/listening-intent.patch','a3ce55fb5a9d114f7dadff285f9264b157e3749366995b0c81ec3c3bd93f9e34'),('ci/c-speech-cancel-terminal-draft/speech-cancel-terminal.patch',SUPPORT[L])])
    return {P:pre,H:h0,R:r,S:s,G:g,L:l},{P:final,H:h1,R:r,S:s,G:g,L:l}
def project(prior,old,new):
    hashes=lambda rows:{p:sha(b) for p,b in rows.items()}
    need(hashes(old)=={**OLD,**SUPPORT} and hashes(new)=={**NEW,**SUPPORT},'exact dependency-closure bytes')
    out={}
    for k,(count,pre,post) in MAPS.items():
        current=prior[k]
        need(len(current)==count and mapsha(current)==pre and all(current.get(p)==h for p,h in {**OLD,**SUPPORT}.items()),'exact current source projection')
        nxt={**current,**NEW}
        need(set(nxt)==set(current) and {p for p in nxt if nxt[p]!=current[p]}==set(NEW) and mapsha(nxt)==post,'exact two-path successor projection')
        need({**nxt,**OLD}==current,'exact map reverse')
        out[k]=nxt
    need(all(out['fullMap'][p]==h for p,h in out['focusMap'].items()),'focus/full scope')
    return out
def derive(repo,ref=AUDIT):
    for a,t in ((AUDIT,TREE),(CURRENT,CTREE)):
        need(git(repo,'rev-parse',a+'^{tree}').decode().strip()==t,'exact reviewed tree')
        git(repo,'merge-base','--is-ancestor',a,ref)
    av=module(repo,ref,AV,'exact_atlas');previous=sys.modules.get('verify');sys.modules['verify']=av
    try:ac=module(repo,ref,AC,'exact_current')
    finally:
        if previous is None:sys.modules.pop('verify',None)
        else:sys.modules['verify']=previous
    prior=ac.project(*ac.inputs(repo,ref))
    old,new=source_rows(repo,ref)
    return prior,old,new,project(prior,old,new)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--ref',default=AUDIT);a=p.parse_args()
    _,_,_,maps=derive(a.repo,a.ref)
    print(json.dumps({'scope':'two-path map projection and six exact source dependency rows only','maps':{k:mapsha(v) for k,v in maps.items()}},sort_keys=True))
