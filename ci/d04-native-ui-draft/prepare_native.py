"""Dormant exact prepared combined35 -> D04 UI case, no build/run/dispatch."""
import argparse,hashlib,importlib.util,json,os,pathlib,re,stat,subprocess as sp,sys
sys.dont_write_bytecode=True
P=pathlib.Path;HERE=P(__file__).resolve().parent
BASE='f4d6c11be6be567ace445b85dcec30615169b897'
CHECK='ci/combined35-compile-draft/check.py';CHECK_SHA='86581f0944f1df87f21260de91ebacf4caf3f8567a80ab040765daa52592c73a'
LIBRARY='DuoReader/LibraryView.swift';STORE='DuoReader/CollectionStore.swift';SHELF='DuoReader/PersonalShelf.swift';DRAWER='DuoReaderUITests/DrawerTests.swift'
FIXTURE='DuoReaderUITests/D04RemovalFocusUITests.swift'
BASE_PINS={LIBRARY:'34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1','DuoReader/LibraryCatalog.swift':'1dec9eb355a2adca7c7d89db3f6f36720c55a3d5f0b7e410eaac757ce513dec9','project.yml':'2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82'}
PREP_PINS={STORE:'cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41',SHELF:'088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059',DRAWER:'5b09597bbaacfa6331a6ce3a4d77a9e7acfa372ce986aeaf0508c3cdbdd21935'}
POST='1e1bf8f9d025257238b8bf4fc1aa8ca2083459dc7b5b9034b525d2ff0dc78826'
PATCH=HERE/'d04-selected-rack-after-combined35.patch';PATCH_SHA='aa4c5304084e5bc4644e4475b86ec7953d98a713ddc1ccb2b537e31946d7ad78'
UI=HERE/'D04RemovalFocusUITests.swift';UI_SHA='8175e421cff4eb3408e5f3cead8d80927c4ebe5f8743c2709c42f4c30e31542e'
PRODUCER='DuoReaderUITests/D04RemovalFocusUITests/testPhoneRemoveLastBFromSurvivingA'
CONSUMERS=('DuoReaderUITests/D04RemovalFocusUITests/testPhoneRemoveSelectedRackAndCollapse','DuoReaderUITests/D04RemovalFocusUITests/testDuoCoverRemoveSelectedRackAndCollapse')
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def regular(p):
    s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'unsafe source '+p.name)
    return p.read_bytes()
def prepare(root,ref,case):
    root=P(root).resolve();need(re.fullmatch('[0-9a-f]{40}',ref) is not None,'exact ref')
    def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
    need(git('rev-parse','HEAD').decode().strip()==ref and sp.run(['git','-C',str(root),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==1,'detached exact prepared checkout')
    git('merge-base','--is-ancestor',BASE,ref)
    need(case==PRODUCER or case in CONSUMERS,'exact one D04 native case')
    need(sha(regular(PATCH))==PATCH_SHA and sha(regular(UI))==UI_SHA,'D04 source draft drift')
    need(sha(git('show',ref+':'+CHECK))==sha(regular(root/CHECK))==CHECK_SHA,'combined checker drift')
    for n,h in BASE_PINS.items():need(sha(git('show',ref+':'+n))==sha(regular(root/n))==h,'unchanged source pin '+n)
    # The historical compiler support resolves its own module path from cwd.
    # Run the exact source verifier in this detached repository, not caller cwd.
    saved_cwd=P.cwd();saved_path=list(sys.path);saved_modules={n:sys.modules.get(n) for n in ('gate','audit')}
    try:
        os.chdir(root)
        for n in saved_modules:sys.modules.pop(n,None)
        spec=importlib.util.spec_from_file_location('d04_combined_checker',root/CHECK);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        third,prior,old,follow,manifest,g,first=m.load(root,ref)
        previous=old.verify_prepared(root,ref,follow,g)
    finally:
        os.chdir(saved_cwd);sys.path[:]=saved_path
        for n,old_module in saved_modules.items():
            if old_module is None:sys.modules.pop(n,None)
            else:sys.modules[n]=old_module
    need(len(previous)==35 and LIBRARY not in previous and FIXTURE not in previous,'exact previous combined35')
    for n,h in PREP_PINS.items():need(n in previous and sha(previous[n])==h,'prepared exact pin '+n)
    dest=root/FIXTURE;need(not dest.exists() and not dest.is_symlink(),'new D04 fixture must be absent')
    if case in CONSUMERS:
        names={r.split(b'\t',2)[2].decode() for r in git('apply','--numstat','-z',str(PATCH)).split(b'\0') if r}
        need(names=={LIBRARY},'one consumer product path')
        git('apply','--check','--whitespace=error',str(PATCH));git('apply','--whitespace=error',str(PATCH))
        need(sha(regular(root/LIBRARY))==POST,'consumer postimage')
    else:need(sha(regular(root/LIBRARY))==BASE_PINS[LIBRARY],'producer consumer path untouched')
    with dest.open('xb') as f:f.write(regular(UI))
    dest.chmod(0o644)
    tracked=set(git('diff','--name-only',ref,'--',*SCOPE).decode().splitlines())
    untracked=set(git('ls-files','--others','--',*SCOPE).decode().splitlines())
    extra={FIXTURE}|({LIBRARY} if case in CONSUMERS else set())
    need(tracked|untracked==set(previous)|extra,'exact D04 UI prepared path scope')
    need(all(regular(root/n)==raw for n,raw in previous.items()),'historical combined35 content changed')
    need(sha(regular(dest))==UI_SHA,'actual installed UI fixture')
    git('diff','--check')
    return dict(version='D04-UI-1',case=case,ref=ref,scope='existing-synthetic-twin-real-ui',sourcePaths=len(previous)+len(extra),candidate='consumer' if case in CONSUMERS else 'producer',combined35=manifest['final'],extra={n:sha(regular(root/n)) for n in sorted(extra)})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=P,required=True);p.add_argument('--ref',required=True);p.add_argument('--case',required=True);a=p.parse_args()
    print(json.dumps(prepare(a.repo,a.ref,a.case),sort_keys=True,separators=(',',':')))
