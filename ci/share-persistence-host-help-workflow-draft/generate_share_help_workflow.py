"""Dormant exact parent Share TXT persistence + host-only help adjunct."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path

ANCHOR="5879c5e2b86a906a3effada268d71f5e260630ec"
BASE="ci/share-persistence-workflow-draft/generate_persistence_workflow.py"
BASE_SHA="5de57ce873db9a36f4238097b2a1616b9dde3c2d762345a0527926fccebd925f"
HELP="ci/duo-host-help-draft"
EXTRA={
 BASE:"100644 blob 217cb6c7f0e7d5123c7e9e8f2c954b80e5cdd851",
 HELP:"040000 tree e009ac193e5a661ca7625cbb02ecf1e0a6ddd737",
}
REVIEWED={
 HELP+"/README.md":"8ad18c41efd69c6915a53a05fb92b7920eaff5370357492a5ac25e8ef21b4d75",
 HELP+"/host_help.py":"82107b98fcf6512b035524e3c2d665d02974668191a2701e33058e5a6ef836f6",
 HELP+"/test_host_help.py":"1b9aa9127797114ade2354b71956d0b3bae82223acec93c2a51cd2bbde9c91d0",
 BASE:BASE_SHA,
}
TITLE="D09 actual TXT Files Share second cold persistence + read-only host help"
WORKFLOW=".github/workflows/duo-share-txt-cold-host-help-d09.yml"
MESSAGE="Verify actual Files Share TXT and second cold persistence with host help [duo-share-txt-cold-host-help]"
ARTIFACT="d09-share-txt-cold-host-help-${{ github.run_id }}"

# Runs strictly AFTER native runner and receipt binding on either outcome.
# Stage in a separate private scratch log because existing actual product
# validators and receiver replay bound the combined run.log to 8 MiB.
# No changes to result, no alternate success, no raw stdout.
ADJUNCT=r'''import json,os,pathlib,stat,subprocess,sys,tempfile
root=pathlib.Path("citation-proof")
log=root/"run.log"
limit=8<<20
def private(info,kind):
    return kind(info.st_mode) and not info.st_mode&0o077 and info.st_uid==os.getuid()
def status(name,rc=None):
    row={"status":name,"hostHelpExit":rc,"productEvidence":False,"capabilityEvidence":False}
    return ("HOST_HELP_ADJUNCT_V1 "+json.dumps(row,sort_keys=True)+"\n").encode()
try:
    if not private(root.lstat(),stat.S_ISDIR):raise ValueError("private proof dir")
    fd=os.open(log,os.O_WRONLY|os.O_APPEND|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"ab") as target:
        before=os.fstat(target.fileno())
        if not private(before,stat.S_ISREG) or before.st_nlink!=1 or not 0<before.st_size<=limit:
            raise ValueError("private existing bounded log")
        data=b""
        with tempfile.TemporaryDirectory(prefix="share-host-help-") as t:
            stage=pathlib.Path(t)/"run.log"
            stage.touch(mode=0o600,exist_ok=False)
            try:
                result=subprocess.run([sys.executable,"-I","-B","ci/duo-host-help-draft/host_help.py","--log",str(stage)],
                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=53,check=False)
                rc=result.returncode
            except subprocess.TimeoutExpired:rc=None
            with os.fdopen(os.open(stage,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as source:
                st=os.fstat(source.fileno())
                if private(st,stat.S_ISREG) and st.st_nlink==1 and st.st_size<=limit:
                    raw=source.read(limit+1)
                    if len(raw)==st.st_size and raw and raw.endswith(b"\n"):
                        data=raw+status("private-help-receipt",rc)
            if not data:data=status("missing-private-help",rc)
        after=os.fstat(target.fileno())
        if (before.st_ino,before.st_dev,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_dev,after.st_size,after.st_mtime_ns):
            raise ValueError("log changed")
        data=b"\n"+data
        if before.st_size+len(data)>limit:data=b"\n"+status("diagnostic-log-capacity")
        if before.st_size+len(data)<=limit:
            target.write(data);target.flush()
except (OSError,ValueError,subprocess.SubprocessError):
    # Unavailable adjunct cannot change the already established formal result.
    pass
'''

def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):return sp.check_output(["git","-C",str(repo),*args],timeout=60)
def digest(data):return hashlib.sha256(data).hexdigest()
def pinned(repo):
    data=git(repo,"show",ANCHOR+":"+BASE)
    need(digest(data)==BASE_SHA,"pinned persistence generator drift")
    p=types.ModuleType("pinned_share_persistence")
    exec(compile(data,BASE,"exec"),p.__dict__)
    return p
def render(repo,parent):
    p=pinned(repo)
    base,depth=p.validate_parent(repo,parent,"share")
    git(repo,"merge-base","--is-ancestor",ANCHOR,parent)
    need(int(git(repo,"rev-list","--count",ANCHOR+".."+parent))+2+base.DEPTH_RESERVE<=depth,"host-help ancestry depth")
    need(not base.entry(repo,parent,WORKFLOW),"one-time host-help variant already exists")
    for path,meta in EXTRA.items():
        row=meta+"\t"+path
        need(base.entry(repo,ANCHOR,path)==row and base.entry(repo,parent,path)==row,"reviewed host-help support drift "+path)
    for path,sha in REVIEWED.items():
        need(digest(git(repo,"show",parent+":"+path))==sha,"reviewed help byte drift "+path)
    title,path,message=p.ROUTES["share"]
    t=p.render(repo,parent,"share")
    replace=base.replace_once
    t=replace(t,"name: "+title,"name: "+TITLE)
    t=t.replace(path,WORKFLOW)
    t=replace(t,message,MESSAGE)
    t=replace(t,"name: d09-share-txt-cold-${{ github.run_id }}","name: "+ARTIFACT)
    ancestors=base.ancestors(True)+(p.ANCHOR,)
    t=replace(t,"for ancestor in "+" ".join(ancestors)+"; do","for ancestor in "+" ".join(ancestors+(ANCHOR,))+"; do")
    old_trees=dict(base.tree_pins(True),**p.EXTRA_TREES)
    all_trees=dict(old_trees,**EXTRA)
    support=base.support_paths(True)+tuple(p.EXTRA_TREES)
    new_support=support+tuple(EXTRA)
    need(set(all_trees)==set(base.PRODUCT+new_support),"exact support mismatch")
    old="\n".join("          "+meta+"\t"+name for name,meta in sorted(old_trees.items()))
    new="\n".join("          "+meta+"\t"+name for name,meta in sorted(all_trees.items()))
    t=replace(t,old,new)
    t=replace(t,"git ls-tree HEAD -- "+" ".join(base.PRODUCT+support)+" | LC_ALL=C sort -k4,4 | cmp - ../trees",
        "git ls-tree HEAD -- "+" ".join(base.PRODUCT+new_support)+" | LC_ALL=C sort -k4,4 | cmp - ../trees")
    t=replace(t,"\n".join("          "+x for x in p.pins(repo,parent,support)),
        "\n".join("          "+x for x in p.pins(repo,parent,new_support)))
    t=replace(t,"          printf 'PERSISTENCE_REGRESSIONS OK\\n' >&3",(
        "          test -z \"$(find "+HELP+" -type l -print)\"\n"
        "          python3 -I -B -m unittest discover -s "+HELP+" -v 3>&-\n"
        "          printf 'PERSISTENCE_REGRESSIONS OK\\n' >&3"))
    # AFTER actual private binder; help never controls result. No stdout/raw.
    t=replace(t,"          phase=SEAL\n","\n".join([
        "          phase=HOST_HELP_ADJUNCT",
        "          python3 -I -B - 3>&- <<'HOST_HELP_ONLY' || true",
        *["          "+line for line in ADJUNCT.rstrip("\n").splitlines()],
        "          HOST_HELP_ONLY",
        "          phase=SEAL",""]))
    need(t.count("actions/upload-artifact@")==1 and t.count("age/age --encrypt")==1 and "run_persistence.sh share 3>&- || result=fail" in t and "duo-d09-root-273" in t,"scope/strict route drift")
    return t

def verify_activation(repo,parent,head):
    data=render(repo,parent).encode();p=pinned(repo);base=p.base_generator(repo);base.exact(head)
    need(git(repo,"show","-s","--format=%P",head).decode().strip()==parent,"wrong direct parent")
    need(git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"wrong trigger")
    need(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+WORKFLOW,"unexpected scope")
    need(base.entry(repo,head,WORKFLOW).startswith("100644 blob "),"wrong activation mode")
    need(git(repo,"show",head+":"+WORKFLOW)==data,"wrong generated bytes")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--repo",type=Path,required=True);a.add_argument("--parent",required=True);a.add_argument("--verify-head")
    args=a.parse_args()
    if args.verify_head:
        verify_activation(args.repo,args.parent,args.verify_head);print("SHARE_HOST_HELP_SCOPE_ONLY_OK")
    else:sys.stdout.write(render(args.repo,args.parent))
