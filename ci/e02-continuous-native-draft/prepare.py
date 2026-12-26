"""Exact combined35 source-only preparation, isolated passive geometry + one UI test."""
import argparse,hashlib,importlib.util,json,re,subprocess as sp,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
RUN='ci/combined35-compile-draft/run.py';RUN_SHA='19d5b0f81ff80fc7697ad143f4b2cc325fa1cf7e9c4a3b6580e9ab0db8f18fe8'
CASE='DuoReaderUITests/E02ContinuousNoteTests/testActualCanvasNoteSaveReflowColdReopen'
DIAGNOSTIC_SHA='46bb26c89eb8057ac416f5c758fc9df0f19fd1964baee565c17352ea330cd66b'
TEST_SHA='e36eb578899ea322eb7ae3152a87f910d7792f7aef4b355d2c865d2be9774fa6'
EXPERIMENT='actual-e02-curated-continuous-note-v1'
SPREAD='DuoReader/SpreadReader.swift';TEST='DuoReaderUITests/E02ContinuousNoteTests.swift'
PINS={'DuoReader/SpreadReader.swift':'14046b24fbcd0c716b7aa4d2153794264bc651f52a9d88bce7163b3f40c33cde','DuoReader/ContinuousReader.swift':'b457289f3fe1c0f7e5afcbaac1e07c77eab3c0512ba16db127d4952dd72c6757','DuoReader/ReadingRecord.swift':'fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6','DuoReader/ReaderScreen.swift':'0a15a1036836b55a3dc5cb0a2e9c6a5e1bd3817b12302615e7de412ae2174b91','DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8','DuoReader/ChapterPagination.swift':'f82f59bf496d5a72b4cf2913f09fc04c2b684fa4a9342ac1a9dd378a7b7e42bc','DuoReader/ReadingNote.swift':'bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a','DuoReader/LampSettings.swift':'5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce','DuoReader/DuoReaderApp.swift':'d3dfaba6264999198f5367e4c1536715ee3d5ce73e8dae2d9a47db9fbd9b06f9'}
ANCHOR=b'                }.frame(width: chapter.size.width, height: chapter.size.height)\n                .contentShape(Rectangle())\n                .onTapGesture(count: 2) { point in'
ADDITION=b'                }.frame(width: chapter.size.width, height: chapter.size.height)\n                .modifier(E02CanvasDiagnostic(chapter: chapter, page: i, enabled: !previewOnly && onOffset != nil && book.storageKey == "reader.sample.mist"))\n                .contentShape(Rectangle())\n                .onTapGesture(count: 2) { point in'
SCOPE=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=60)
def regular(p):
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,'unsafe exact file '+str(p));return p.read_bytes()
def read_source(name):return regular(HERE/name)
def transformed(raw):
    need(sha(raw)==PINS[SPREAD] and raw.count(ANCHOR)==1,'exact original actual Canvas drift')
    result=raw.replace(ANCHOR,ADDITION)+b'\n'+read_source('canvas_probe.swift.txt')
    need(sha(result)==DIAGNOSTIC_SHA,'exact generated diagnostic drift');return result
def source_binding(ref):
    return dict(commit=ref,case=CASE,experiment=EXPERIMENT,product=PINS,spreadDiagnosticSHA256=DIAGNOSTIC_SHA,testSHA256=TEST_SHA)
def load_combined(root,ref):
    need(re.fullmatch(r'[0-9a-f]{40}',ref) is not None and git(root,'rev-parse','HEAD').decode().strip()==ref,'exact current ref')
    need(git(root,'show',ref+':'+RUN)==regular(root/RUN) and sha(regular(root/RUN))==RUN_SHA,'exact combined35 runner')
    need(Path.cwd().resolve()==root.resolve(),'run from candidate root')
    spec=importlib.util.spec_from_file_location('e02_combined35_runner',root/RUN);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    c=m.module(ref);third,prior,old,follow,manifest,g,first=c.load(root,ref)
    return old,follow,g
def exact_prepared(root,ref):
    old,follow,g=load_combined(root,ref);old.verify_prepared(root,ref,follow,g)
    for path,h in PINS.items():need(sha(regular(root/path))==h,'E02 exact prepared product '+path)
    need(not (root/TEST).exists() and not (root/TEST).is_symlink(),'existing UI test prohibited')
    return {str(p.relative_to(root)):sha(regular(p)) for scope in SCOPE for p in ([root/scope] if (root/scope).is_file() else (root/scope).rglob('*')) if p.is_file() or p.is_symlink()}
def prepare(root,ref):
    before=exact_prepared(root,ref);spread=root/SPREAD;target=root/TEST
    updated=transformed(regular(spread));test=read_source('E02ContinuousNoteTests.swift');need(sha(test)==TEST_SHA,'exact E02 UI test drift');spread.write_bytes(updated);target.write_bytes(test)
    after={str(p.relative_to(root)):sha(regular(p)) for scope in SCOPE for p in ([root/scope] if (root/scope).is_file() else (root/scope).rglob('*')) if p.is_file() or p.is_symlink()}
    need(set(after)-set(before)=={TEST} and not set(before)-set(after) and {n for n,v in before.items() if after[n]!=v}=={SPREAD},'only passive Canvas diagnostic + exact UI test permitted')
    verify_after(root,ref)
    print('E02_SOURCE_BINDING '+json.dumps(source_binding(ref),sort_keys=True),flush=True)
def verify_after(root,ref):
    old,follow,g=load_combined(root,ref);initial,final=follow.reconstruct(root,ref)
    tracked={n for n,h in initial.items() if h is not None};untracked=set(initial)-tracked|{TEST}
    names=lambda raw:set(raw.decode().rstrip('\0').split('\0'))-{''}
    need(names(git(root,'diff','--no-ext-diff','--name-only','-z',ref,'--',*SCOPE))==tracked|{SPREAD},'E02 exact post-build tracked scope')
    need(names(git(root,'ls-files','--others','-z','--',*SCOPE))==untracked,'E02 exact post-build untracked scope')
    for name,raw in final.items():
        if name!=SPREAD:need(regular(root/name)==raw,'E02 exact combined35 post-build source '+name)
    need(sha(regular(root/SPREAD))==DIAGNOSTIC_SHA and sha(regular(root/TEST))==TEST_SHA,'E02 exact diagnostic/test post-build source')
    for name,digest in PINS.items():
        if name!=SPREAD:need(sha(regular(root/name))==digest,'E02 exact supporting source '+name)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ref',required=True);a=p.parse_args();prepare(Path.cwd(),a.ref)
