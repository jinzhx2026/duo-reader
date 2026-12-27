"""Exact same36 D01 overlay plus one actual ordinary-phone UI diagnostic source."""
import argparse,hashlib,importlib.util,json,re,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
DIR='ci/d01-recent-ui-draft';SOURCE='ci/d01-recent-layout-draft'
OLD='ci/combined36-purge-filelist-draft/run.py'
FREEZE='50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33';TREE='9a074e6d3187614e04182fbf417898f619e39bc9'
CASE='DuoReaderUITests/D01RecentFallbackUITests/testPhoneFallbackFourAndActualTwoRecentNoFill'
UI='DuoReaderUITests/D01RecentFallbackUITests.swift'
MAP36='0739c4d9d83d7e5180c01dd0fd0e998057ef4253ae1cee7611948628399dd9fa'
PINS={
 OLD:'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',
 SOURCE+'/Fixture.swift.in':'b76460ce8b07333abba4a25512b7217209134305d1649e48c5ce22ca1639f66d',
 SOURCE+'/README.md':'c8f3db1c5dbb22f9d047b41fc302ee76feb29a851eed02232f10dc2a1de9414a',
 SOURCE+'/check.py':'c595549c007ced93bd151147adb174614802675e334907902982dd0eeaef88bb',
 SOURCE+'/d01-visible-fallback-after36.patch':'b6a3e14ee1bd5af49171d559ea4cbcc84370aa74fa624b897b8d8a0a6407f5a0',
 SOURCE+'/manifest.json':'c76ff77c5faae974acc669eccc954f73c4d0c025381076fb552790a37b945b24',
 SOURCE+'/test_check.py':'7d0f7cd8ef2a011406f22815bb4e9fc0d9cc8ecd6d636924ba9af0862d5a840a',
 DIR+'/D01RecentFallbackUITests.swift':'810db27318fa81f986b0b8ad97c29281c93c0ead16e269f871958f10e5cb6f9a',
 DIR+'/replay.py':'8a4b97636a7b2589acb1e1d2a6870627404d29a11e78afb21674419dcd551dc9',
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def module(root,ref,path,name):
    p=root/path;raw=sp.check_output(['git','--no-replace-objects','-C',str(root),'show',ref+':'+path],timeout=30)
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(raw)==sha(p.read_bytes())==PINS[path],'exact module '+path)
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def load(root,ref):
    root=Path(root).resolve()
    base=module(root,ref,OLD,'prior36_d01ui')
    _,_,_,prior,old,previous,m,prior_map,g,first,filelist=base.load(root,ref)
    g.git(root,'merge-base','--is-ancestor',FREEZE,ref)
    need(g.git(root,'show','-s','--format=%T',FREEZE).decode().strip()==TREE,'exact D01 width source freeze')
    for path,h in PINS.items():
        g.source_input(root,ref,path,h)
        if not path.startswith(DIR+'/'):need(sha(g.blob(root,FREEZE,path))==h,'frozen D01 width support')
    need(g.git(root,'ls-tree','-r',ref,'--',SOURCE)==g.git(root,'ls-tree','-r',FREEZE,'--',SOURCE),'exact D01 source folder')
    source=module(root,ref,SOURCE+'/check.py','actual_d01_width_ui_base')
    source_manifest=source.manifest(root,ref);map36=source_manifest['newMap']
    need(len(map36)==36 and mapsha(map36)==MAP36 and UI not in map36 and g.blob(root,ref,UI,True) is None,'exact D01 same36 plus one new UI case')
    h=PINS[DIR+'/D01RecentFallbackUITests.swift'];finalmap={**map36,UI:h}
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            sm,initial,final,_=source.load(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==map36,'exact D01 same36 source')
            data=g.source_input(rr,rf,DIR+'/D01RecentFallbackUITests.swift',h)
            initial[UI]=None;final[UI]=data
            need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==finalmap,'exact one diagnostic UI source')
            return initial,final
    return old,Overlay(),g,finalmap
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('mode',choices=('check','prepare','verify'));a.add_argument('--ref',required=True);p=a.parse_args()
    root=Path.cwd();old,follow,g,finalmap=load(root,p.ref)
    if p.mode=='check':follow.reconstruct(root,p.ref);print('D01_RECENT_UI_SOURCE_ONLY_CHECK OK',mapsha(finalmap),flush=True)
    elif p.mode=='prepare':old.prepare(root,p.ref,follow,g);print('D01_RECENT_UI_SOURCE_ONLY_PREPARED OK',flush=True)
    else:old.verify_prepared(root,p.ref,follow,g);print('D01_RECENT_UI_SOURCE_ONLY_VERIFIED OK',flush=True)
if __name__=='__main__':main()
