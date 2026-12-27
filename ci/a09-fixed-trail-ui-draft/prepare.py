"""Exact A09 same36 source plus one noninstrumented fixed-Duo XCTest."""
import argparse,hashlib,importlib.util,json,re,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/a09-fixed-trail-ui-draft"
SOURCE="ci/a09-fixed-trail-36-compile-draft"
BASE=SOURCE+"/run.py"
FREEZE="072bda5992d480102ea73c7c31cc1d7041792131";TREE="70f8e27b873ece16d973ade623a5a1bc3dd3bc8c"
MAP36="f0340f46d62038fb208d3f0556199eb8ea74a1a8736984949820ccb091f75214"
UI="DuoReaderUITests/A09FixedTrailUITests.swift"
CASE="DuoReaderUITests/A09FixedTrailUITests/testActualInnerFixedTrailOrdinaryAndImportant"
PINS={
 BASE:"b375bf83f7a684196f29bebc776388a36d657c24c51cba7e981b24aeaad25ed1",
 SOURCE+"/README.md":"5115ff31aad9e74096240f04ad012d02e96faa3e1b888520b22146e1cfcad80d",
 SOURCE+"/test_run.py":"da92279368035d8dcc69cddb4f8a69fa7b8482034cb488c7f762cee82b9f50ca",
 DIR+"/A09FixedTrailUITests.swift":"0c190f72fe68757aa3c82a44671966679a5eba108ceb0a56bd2e466ed45c646f",
 DIR+"/replay.py":"40dfb94e1eff4a7ffe6682620daa69b50a7a28478c5383a15b70bc3b4f0212d5",
}
SUPPORT={
 "DuoReader/DuoReaderApp.swift":"d3dfaba6264999198f5367e4c1536715ee3d5ce73e8dae2d9a47db9fbd9b06f9",
 "DuoReader/ShelfView.swift":"1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8",
 "DuoReader/PaperTools.swift":"c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed",
 "DuoReader/HingeBookWindow.swift":"8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b",
 "DuoReader/ReadingNote.swift":"bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a",
 "DuoReader/LibraryTexts.swift":"051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8",
 "DuoReader/ReaderScreen.swift":"0a15a1036836b55a3dc5cb0a2e9c6a5e1bd3817b12302615e7de412ae2174b91",
 "DuoReader/StarAtlas.swift":"a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9",
 "DuoReader/ReadingRecord.swift":"fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6",
 "DuoReaderUITests/ShelfAtlasTests.swift":"39e5ac02b06f3513da448332e23dc23e0664e34834023a986efb5a3799acf6d6",
 "project.yml":"2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82",
}
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def module(root,ref,path):
    file=root/path;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+path],timeout=30)
    need(file.resolve()==file and file.is_file() and file.stat().st_nlink==1 and sha(file.read_bytes())==sha(raw)==PINS[path],"exact A09 compiled source gate")
    spec=importlib.util.spec_from_file_location("a09_exact_ui_basis",file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def load(root,ref):
    root=Path(root).resolve();base=module(root,ref,BASE)
    _,prior,old,previous,m,map36,g,first,filelist=base.load(root,ref)
    g.git(root,"merge-base","--is-ancestor",FREEZE,ref)
    need(g.git(root,"show","-s","--format=%T",FREEZE).decode().strip()==TREE,"exact A09 strict source freeze")
    for p,h in PINS.items():
        g.source_input(root,ref,p,h)
        if p.startswith(SOURCE+"/"):need(sha(g.blob(root,FREEZE,p))==h,"exact frozen A09 strict input")
    need(g.git(root,"ls-tree","-r",ref,"--",SOURCE)==g.git(root,"ls-tree","-r",FREEZE,"--",SOURCE),"exact strict source package")
    need(len(map36)==36 and mapsha(map36)==MAP36 and UI not in map36 and g.blob(root,ref,UI,True) is None,"exact A09 base36 and one new diagnostic")
    test=DIR+"/A09FixedTrailUITests.swift";finalmap={**map36,UI:PINS[test]}
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==map36,"exact prior A09 same36")
            for n,h in SUPPORT.items():
                data=final[n] if n in final else g.source_input(rr,rf,n,h)
                need(sha(data)==h,"exact unchanged actual UI support "+n)
            initial[UI]=None;final[UI]=g.source_input(rr,rf,test,PINS[test])
            need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==finalmap,"exact A09 36 plus one UI")
            return initial,final
    return old,Overlay(),g,finalmap
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("check","prepare","verify"));p.add_argument("--ref",required=True);a=p.parse_args()
    root=Path.cwd();old,follow,g,finalmap=load(root,a.ref)
    if a.mode=="check":follow.reconstruct(root,a.ref);print("A09_FIXED_TRAIL_UI_SOURCE_ONLY_CHECK OK",mapsha(finalmap),flush=True)
    elif a.mode=="prepare":old.prepare(root,a.ref,follow,g);print("A09_FIXED_TRAIL_UI_SOURCE_ONLY_PREPARED OK",flush=True)
    else:old.verify_prepared(root,a.ref,follow,g);print("A09_FIXED_TRAIL_UI_SOURCE_ONLY_VERIFIED OK",flush=True)
if __name__=="__main__":main()
