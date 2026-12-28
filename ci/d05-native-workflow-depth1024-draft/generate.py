"""Dormant D05 depth1024 successor of exact existing native V2 renderer."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
OLD="ci/d05-native-workflow-draft"
DIR="ci/d05-native-workflow-depth1024-draft"
FILES=("README.md","generate.py","test_generate.py")
FREEZE="2fe3a6ebcc1a4fbdd72115a863decbc7c953e539"
TREE="54d769ba6262cebcee095241f3ed476e648883b1"
AUDIT="73984dbb402becaf523ff985652e9143aceeb116"
AUDIT_TREE="e5514fe142f1305af07a8b84dc9686868b4b9f1e"
OLD_PINS={"README.md":"b33cde04e36d9bff42f0fabf1c07dd152231a70d96d8804285e4b918a4315f4e",
 "generate.py":"65b972733d4d6b066c36c713fd14bbc2aa16e83952452f01ac9becaa004b472f",
 "test_generate.py":"5e0278935337707855de2ad5f303223489400b9fa1d7a3a61faecf56fd8a897b"}
OLD_PATH=".github/workflows/duo-d05-category-draft-phone-native-v2.yml"
NEW=".github/workflows/duo-d05-category-draft-phone-native-depth1024-v2.yml"
MESSAGE="Verify actual D05 ordinary phone classification validation and confirmation depth1024 [duo-d05-category-draft-phone-native-depth1024-v2]"
EXPECTED_PIN_COUNT=40
DERIVED_SHA="5bca16518edc375d0d038b2921bfa6c6ab50bf6cadaecb699cb0b6eeeb973ac4"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def row(repo,ref,path):return git(repo,"ls-tree",ref,"--",path)
def blob(repo,ref,path):
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path.encode())+rb"\n",row(repo,ref,path)) is not None,"exact regular blob")
    return git(repo,"show",ref+":"+path)
def once(t,a,b,count=1):
    need(t.count(a)==count,"exact old renderer anchor "+a[:55]);return t.replace(a,b)
def derive(raw):
    need(sha(raw)==OLD_PINS["generate.py"],"exact old D05 renderer")
    t=raw.decode()
    t=once(t,'duo-d05-category-draft-phone-native-v2','duo-d05-category-draft-phone-native-depth1024-v2',3)
    t=once(t,'classification validation and confirmation [duo-d05','classification validation and confirmation depth1024 [duo-d05')
    t=once(t,'TITLE="D05 actual ordinary phone category draft validation and confirmation V2"','TITLE="D05 actual ordinary phone category draft validation and confirmation V2 depth1024"')
    t=once(t,'EXPECTED_PIN_COUNT=37','EXPECTED_PIN_COUNT=40')
    t=once(t,'def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)',
             'def git(*a):return sp.check_output(["git","--no-replace-objects","-C",str(REPO),*a],timeout=120)')
    t=once(t,'frozen=((FROZEN,TREE),(UI_FREEZE,UI_TREE),(GROUP_FREEZE,GROUP_TREE),(NATIVE,NATIVE_TREE))',
             'frozen=((FROZEN,TREE),(UI_FREEZE,UI_TREE),(GROUP_FREEZE,GROUP_TREE),(NATIVE,NATIVE_TREE),(PRIOR_OUTER,PRIOR_TREE),(AUDIT_REF,AUDIT_TREE))')
    t=once(t,'need(blob(parent,OWN+"/generate.py")==Path(__file__).read_bytes(),"exact committed outer generator")',
             'need(blob(parent,OWN+"/generate.py")==OLD_RAW,"exact committed prior outer generator")')
    anchor='    need(len(pins)==EXPECTED_PIN_COUNT,"exact D05 total transitive input scope")'
    add='''    new_own=git("ls-tree",parent+":"+NEXT).decode().splitlines()
    need(len(new_own)==len(names) and all(r.startswith("100644 blob ") for r in new_own) and sorted(r.split("\\t",1)[1] for r in new_own)==list(names),"exact successor outer inventory")
    need(blob(parent,NEXT+"/generate.py")==Path(SUCCESSOR_PATH).read_bytes(),"exact committed successor renderer")
    for n in names:pins[NEXT+"/"+n]=sha(blob(parent,NEXT+"/"+n))
    trees[NEXT]=git("ls-tree","-r",parent,"--",NEXT)
'''
    t=once(t,anchor,add+anchor)
    t=once(t,'for ref in (BASE,FROZEN,UI_FREEZE,GROUP_FREEZE,NATIVE)}','for ref in (BASE,FROZEN,UI_FREEZE,GROUP_FREEZE,NATIVE,PRIOR_OUTER,AUDIT_REF)}')
    t=once(t,'depth=next((n for n in (128,256) if max(values.values())+2+8<=n),None);need(depth is not None,"bounded ancestry depth insufficient")',
             'depth=1024;need(max(values.values())+1+8<depth,"bounded1024 ancestry reserve insufficient")')
    t=once(t,'d05-category-transfer','d05-category-depth1024-transfer')
    t=once(t,'d05-category-failed','d05-category-depth1024-failed')
    t=once(t,'$RUNNER_TEMP/d05-category.','$RUNNER_TEMP/d05-category-depth1024.')
    t=once(t,'name: d05-category-phone-v2-','name: d05-category-phone-depth1024-v2-')
    out=t.encode();need(sha(out)==DERIVED_SHA,"exact derived D05 renderer postimage");return out
def old_source(repo,parent):
    need(re.fullmatch("[0-9a-f]{40}",parent) and git(repo,"rev-parse",parent).decode().strip()==parent and git(repo,"rev-parse","--is-shallow-repository").strip()==b"false","complete exact parent")
    for ref,tree in ((FREEZE,TREE),(AUDIT,AUDIT_TREE)):
        need(git(repo,"rev-parse",ref+"^{tree}").decode().strip()==tree,"exact prior outer/audit tree")
        git(repo,"merge-base","--is-ancestor",ref,parent)
    need(row(repo,parent,OLD)==row(repo,FREEZE,OLD),"exact prior outer tree unchanged")
    for n,h in OLD_PINS.items():need(sha(blob(repo,parent,OLD+"/"+n))==sha(blob(repo,FREEZE,OLD+"/"+n))==h,"exact prior outer file")
    for p in (OLD_PATH,NEW):
        need(not row(repo,parent,p) and not git(repo,"log","--format=%H",FREEZE+".."+parent,"--",p),"route already present or consumed")
    return blob(repo,parent,OLD+"/generate.py")
def renderer(repo,parent):
    repo=Path(repo).resolve();raw=old_source(repo,parent)
    m=types.ModuleType("d05_depth1024_derived");m.__file__=str(repo/(OLD+"/generate.py"))
    m.__dict__.update(REPO=repo,PRIOR_OUTER=FREEZE,PRIOR_TREE=TREE,AUDIT_REF=AUDIT,AUDIT_TREE=AUDIT_TREE,
                      OLD_RAW=raw,NEXT=DIR,SUCCESSOR_PATH=str(Path(__file__).resolve()))
    exec(compile(derive(raw),m.__file__,"exec"),m.__dict__)
    need(m.NEW==NEW and m.MESSAGE==MESSAGE and m.EXPECTED_PIN_COUNT==EXPECTED_PIN_COUNT,"exact successor trigger/scope")
    return m
def render(repo,parent):return renderer(repo,parent).render(parent)
def verify(repo,parent,head):return renderer(repo,parent).verify(parent,head)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",required=True,type=Path);p.add_argument("--parent",required=True);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print("D05_DEPTH1024_SCOPE_ONLY_OK")
    else:sys.stdout.write(render(a.repo,a.parent)[0])
