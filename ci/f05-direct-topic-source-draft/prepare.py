"""Exact combined36 source overlay for one independent F05 product slice."""
import argparse,hashlib,importlib.util,json,os,subprocess as sp,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
CHECK='ci/combined36-d04-consumer-draft/check.py';CHECK_SHA='6ebbcf6fd26bd6535faaf3bcc545b92560fb62c8bac1f4727a8ff289ef8f9a38'
MANIFEST='ci/combined36-d04-consumer-draft/manifest.json';MANIFEST_SHA='0c0812a39a485ea7e118cf9a19c05710c9e89532547535857789db70eab0b27e'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
STAR='DuoReader/StarAtlas.swift';HELPER='DuoReader/AtlasTopicSourceRoute.swift'
STAR_PRE='a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9';STAR_POST='e7f4fae283bd52f65e291021346b2b1c99f0822a6817c61b901b28fb8f9bf9e0'
PATCH_SHA='06871978866bfd5febf61b69d2b33ccb52814d33e19f50ef088e3672566ab8ba'
HELPER_SHA='e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2'
FIXTURE='TopicSourceRouteTests.swift';FIXTURE_SHA='489c3bc80034396525ba16bf5c4ab9d7e4a3303aa7fd2a9ac13c51bc0425f4e0'
DEPENDENCIES={
 'DuoReader/KnowledgeMap.swift':'ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1',
 'DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8',
 'DuoReader/ReadingRecord.swift':'fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6',
 'DuoReader/ReadingWindow.swift':'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff',
 'DuoReader/ReaderLayout.swift':'66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06',
 'DuoReader/AtlasTopicCheck.swift':'1bbd911e25520b68e2eeb5b11fd6515fccf06b6130897030baca7fa3247feb9d'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,path,digest):
    p=repo/path;raw=git(repo,'show',ref+':'+path)
    need(p.resolve()==p and p.read_bytes()==raw and sha(raw)==digest,'reviewed source drift '+path);return raw
def local(path,digest):
    p=HERE/path;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==digest,'exact F05 source '+path);return raw
def overlay(repo,ref):
    repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked out predecessor')
    exact(repo,ref,CHECK,CHECK_SHA);exact(repo,ref,MANIFEST,MANIFEST_SHA)
    spec=importlib.util.spec_from_file_location('f05_combined36_exact',repo/CHECK);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    _,old,manifest,_=m.load(repo,ref);initial,rows=old.reconstruct(repo,ref)
    need(len(rows)==36 and {k:sha(v) for k,v in rows.items()}==manifest['final'],'exact combined36 source')
    need(sha(rows[STAR])==STAR_PRE and HELPER not in rows and not git(repo,'ls-tree',ref,'--',HELPER),'exact F05 preimages')
    dependencies={}
    for p,h in DEPENDENCIES.items():
        raw=rows[p] if p in rows else exact(repo,ref,p,h)
        need(sha(raw)==h,'exact F05 dependency '+p);dependencies[p]=raw
    return rows,dependencies
def transform(old,patch):
    need(sha(old)==STAR_PRE and sha(patch)==PATCH_SHA,'exact F05 preimage/patch')
    with tempfile.TemporaryDirectory(prefix='f05-topic-transform-') as d:
        root=Path(d).resolve();path=root/STAR;path.parent.mkdir();path.write_bytes(old);path.chmod(0o644);p=root/'candidate.patch';p.write_bytes(patch)
        names=git(root,'apply','--numstat','-z',str(p)).split(b'\0')
        need({x.split(b'\t',2)[2].decode() for x in names if x}=={STAR},'exact one existing product path')
        git(root,'apply','--check','--whitespace=error',str(p));git(root,'apply','--whitespace=error',str(p));new=path.read_bytes();need(sha(new)==STAR_POST,'exact UI postimage')
        git(root,'apply','--reverse','--check',str(p));git(root,'apply','--reverse',str(p));need(path.read_bytes()==old,'exact reverse UI patch')
        git(root,'apply','--whitespace=error',str(p));need(path.read_bytes()==new,'exact reapply UI patch');return new
def render(repo,ref):
    old,deps=overlay(repo,ref);new=transform(old[STAR],local('topic-source.patch',PATCH_SHA));helper=local('AtlasTopicSourceRoute.swift',HELPER_SHA)
    final=dict(old,**{STAR:new,HELPER:helper})
    need(len(final)==37 and {p for p in final if p not in old or final[p]!=old[p]}=={STAR,HELPER},'only new F05 helper and UI path')
    return final,deps
def prepare(repo,ref,out):
    out=Path(out).resolve();repo=Path(repo).resolve();need(not os.path.lexists(out) and not out.is_relative_to(repo),'fresh isolated output')
    final,deps=render(repo,ref);out.mkdir(mode=0o700);report=dict(base=ref,scope='F05 direct topic exact source only',changed={p:sha(final[p]) for p in (STAR,HELPER)},f05Overlay37={p:sha(b) for p,b in final.items()})
    for p in (STAR,HELPER):
        q=out/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(final[p]);q.chmod(0o644)
    (out/'manifest.json').write_text(json.dumps(report,sort_keys=True,separators=(',',':')))
    return report
def fixture(repo,ref,swiftc):
    repo=Path(repo).resolve();final,deps=render(repo,ref);raw=local(FIXTURE,FIXTURE_SHA)
    with tempfile.TemporaryDirectory(prefix='f05-route-swift-') as d:
        top=Path(d).resolve();files=[]
        for p,b in {**{p:b for p,b in deps.items() if not p.endswith('AtlasTopicCheck.swift')},HELPER:final[HELPER],FIXTURE:raw}.items():
            f=top/Path(p).name;f.write_bytes(b);files.append(str(f))
        exe=top/'fixture';sp.run([swiftc,*files,'-o',str(exe)],check=True,timeout=180)
        out=sp.check_output([str(exe)],timeout=30);need(out.strip()==b'F05_DIRECT_TOPIC_SOURCE_ROUTE_OK','actual Swift fixture marker');print(out.decode().strip())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--swiftc');a=p.parse_args()
    need(bool(a.out)!=bool(a.swiftc),'one mode')
    if a.out:prepare(a.repo,a.ref,a.out);print('F05_SOURCE_ONLY_PREPARED')
    else:fixture(a.repo,a.ref,a.swiftc)
