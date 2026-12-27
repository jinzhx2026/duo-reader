"""Depth-only rebind of exact dormant A07 V2; no native activation."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
V2="ci/a07-progress-native-v2-workflow-draft/generate.py"
V1="ci/a07-progress-native-workflow-draft/generate.py"
COMBINED="ci/combined35-workflow-draft/build_wiring.py"
PINS={V2:"98ac1f8674208508eb65a7f6985f86dc8f68576d3e67307c4d0ba4c263811ea3",V1:"58981c62de1b2aafb68a5846fd2a6b666bcf77e0bcd14fb02ff25b1018d209e7",COMBINED:"834aca476fac8a3b0e88817ff9a20654391882570b7b514f485142fe4a965d41"}
FREEZE="48ab073148ce63c0dd0d1aa9fe025fc471837f6d";TREE="240df5d6c2b39e999311abe2c9b983d10c39309c"
OLD=".github/workflows/duo-a07-progress-orientation-native-v2.yml"
NEW=".github/workflows/duo-a07-progress-orientation-native-v2-depth-rebind.yml"
MESSAGE="Verify actual A07 phone progress orientation cancellation and reopen V2 depth rebind [duo-a07-progress-orientation-native-v2-depth-rebind]"
DEPTH=1024
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(ref,p):
    row=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe exact input")
    return git("show",ref+":"+p)
def once(s,a,b):
    need(s.count(a)==1,"exact depth/alias template drift "+a[:60]);return s.replace(a,b)
def exact_module(raw,name,path):
    m=types.ModuleType(name);m.__file__=path;exec(compile(raw,path,"exec"),m.__dict__);return m
def widened_module(raw,name,path):
    if path not in PINS:return exact_module(raw,name,path)
    need(sha(raw)==PINS[path],"exact nested generator bytes")
    text=raw.decode();old='need(max(values.values())+2<=256,"bounded depth256 insufficient")'
    text=once(text,old,f'need(max(values.values())+2<={DEPTH},"bounded depth{DEPTH} insufficient")')
    m=exact_module(text,name,path)
    if path in (V1,V2):m.module=widened_module
    return m
def render(parent):
    need(re.fullmatch("[0-9a-f]{40}",parent) is not None and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(git("rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact reviewed source freeze")
    git("merge-base","--is-ancestor",FREEZE,parent)
    need(not git("ls-tree",parent,"--",OLD,NEW),"old/new A07 V2 workflow must be unconsumed")
    for p,h in PINS.items():need(sha(blob(FREEZE,p))==sha(blob(parent,p))==h,"exact immutable nested generator "+p)
    v=widened_module(blob(parent,V2),"a07_v2_reviewed_depth_only",V2)
    # Old V2 generates a distinct path via its reviewed V1 generator. No
    # modified product/fixture/runner/receipt bytes or new UI assertions.
    v.NEW=NEW;v.MESSAGE=MESSAGE
    text,pins,values=v.render(parent)
    need(len(pins)==143 and all(pins[p]==PINS[p] for p in (V1,COMBINED)),"exact original transitive pins")
    need(max(values.values())+2<=DEPTH,"bounded depth insufficient")
    text=once(text,"--depth=256 https://github.com/jinzhx2026/duo-reader.git",f"--depth={DEPTH} https://github.com/jinzhx2026/duo-reader.git")
    text=once(text,"name: a07-progress-phone-v2-","name: a07-progress-phone-v2-depth-rebind-")
    text=text.replace("a07-progress-v2-transfer","a07-progress-v2-depth-rebind-transfer").replace("a07-progress-v2-failed","a07-progress-v2-depth-rebind-failed").replace("$RUNNER_TEMP/a07-progress-v2.","$RUNNER_TEMP/a07-progress-v2-depth-rebind.")
    # V2 generator itself becomes a new runtime input pin, alongside original 143.
    need(V2 not in pins,"unexpected V2 generator pin")
    pins[V2]=PINS[V2]
    a="          cat > ../inputs <<'INPUTS'"
    b="          INPUTS\n"
    need(text.count(a)==text.count(b)==1,"exact original pin block")
    i=text.index(a)+len(a);j=text.index(b,i)
    text=text[:i]+"\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items()))+text[j:]
    need(len(pins)==144 and "workflow_dispatch" not in text and "secrets." not in text and text.count("a07.py run-disposable")==1 and text.count("seal.sh phone")==1,"exact native-only depth rebind")
    return text,pins,values
def verify(parent,head):
    text,_,_=render(parent)
    need(re.fullmatch("[0-9a-f]{40}",head) is not None and git("show","-s","--format=%P",head).decode().strip()==parent,"exact direct child")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact activation path")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==text.encode(),"exact activation bytes/mode")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("A07_DEPTH_REBIND_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required")
        text,pins,values=render(a.parent);out=a.out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
        need(out!=repo and repo not in out.parents,"output outside checkout")
        dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open("x") as f:f.write(text)
        print("A07_DEPTH_REBIND",len(pins),max(values.values())+1,sha(text.encode()),MESSAGE)
