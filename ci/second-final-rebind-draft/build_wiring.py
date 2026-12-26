"""Rebind unchanged final 84-pin aggregate after unallocated cancellation."""
import argparse, hashlib, re, subprocess as sp
from pathlib import Path
OLD=".github/workflows/duo-second-batch-final-d07-e06-aggregate.yml"
NEW=".github/workflows/duo-second-batch-final-d07-e06-rebind.yml"
MESSAGE="Rebind final second batch in new allocation window [duo-second-batch-final-d07-e06-rebind]"
ACTIVATION="b8d13731ef26871b412385d8c021d0c816edcc21"
LATEST="0e410406aa3b8551312cddfd6262a6a0a6ec976f"
TEMPLATE="776ce62a61c247c639e0ec84f24756f2df7a293fb0e50fbf122e509de44d77c4"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
OLD_PARENT="15baf990692ab4e358e7c0dfc9afe9b01a758cce"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*args):return sp.check_output(["git","--no-replace-objects",*args],timeout=60)
def sha(data):return hashlib.sha256(data).hexdigest()
def blob(ref,path):
    r=git("ls-tree","-z",ref,"--",path)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path.encode())+rb"\0",r) is not None,"unsafe input "+path)
    return git("show",ref+":"+path)
def replace(t,old,new,count=1):
    need(t.count(old)==count,"exact template drift "+old)
    return t.replace(old,new)
def block(t,start,end,body):
    need(t.count(start)==t.count(end)==1,"exact template block")
    a=t.index(start)+len(start);b=t.index(end,a)
    return t[:a]+body+t[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history required")
    need(not git("ls-tree",parent,"--",NEW),"rebind workflow already exists")
    need(not git("diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal product drift")
    raw=blob(ACTIVATION,OLD)
    need(sha(raw)==TEMPLATE and sha(blob(parent,OLD))==TEMPLATE,"old activation/template changed")
    t=raw.decode()
    pins={}
    pinblock=t.split("          cat > ../inputs <<'END'\n",1)[1].split("          END\n          printf",1)[0]
    for line in pinblock.splitlines():
        match=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line)
        need(match is not None,"old pinned input line")
        h,p=match.groups();need(p not in pins,"duplicate old pin");pins[p]=h
    need(len(pins)==84,"unchanged 84 input pins")
    for path,h in pins.items():need(sha(blob(ACTIVATION,path))==h and sha(blob(parent,path))==h,"old or current pin drift "+path)
    oldancestry=t.split("          # BEGIN PINNED BASELINE ANCESTRY\n",1)[1].split("          # END PINNED BASELINE ANCESTRY",1)[0]
    refs=re.findall(r"^          git cat-file -e ([0-9a-f]{40})\^\{commit\}$",oldancestry,re.M)
    need(len(refs)==10 and len(set(refs))==10 and BASE in refs,"exact old ancestry count")
    values={}
    for ref in [*refs,ACTIVATION,LATEST]:
        git("merge-base","--is-ancestor",ref,parent)
        values[ref]=int(git("rev-list","--count",ref+".."+parent))
    need(max(values.values())+2<=256,"exact bound depth256 insufficient")
    # Preserve original execution and 84-pin manifest verbatim, replacing
    # only identifying workflow path/name/message, parent and ancestor counts.
    t=replace(t,"name: Final second batch D07 directory-entry and E06 boundary aggregate","name: Final second batch exact allocation rebind")
    t=replace(t,OLD,NEW,3)
    t=replace(t,OLD_PARENT,parent,3)
    t=replace(t,"Compile final second batch with D07 directory-entry and E06 boundary repairs [duo-second-batch-final-d07-e06-aggregate]",MESSAGE)
    ancestry="\n"+''.join(f"          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test \"$(git rev-list --count {r}..HEAD)\" = \"{n+1}\"\n" for r,n in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=replace(t,"second-batch-final-d07-e06-diagnostics-","second-batch-final-d07-e06-rebind-diagnostics-")
    need(t.split("          cat > ../inputs <<'END'\n",1)[1].split("          END\n          printf",1)[0]==pinblock,"runtime pins changed")
    return t,pins,values
def build(parent,out):
    text,pins,values=render(parent)
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    path=out/NEW;path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("x") as f:f.write(text)
    print("FINAL ALLOCATION REBIND",parent,len(pins),max(values.values())+1,sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();build(a.parent,a.out)
