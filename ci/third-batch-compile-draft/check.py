"""Dormant exact 34-source third-batch source reconstruction and F04 check."""
import hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
MANIFEST_SHA="7059eae7e50dea7c28e97b8bd66964944c107fbfe5081a66b857db7e0eb2597e"
PRIOR="ci/d07-directory-entry-followup/run.py"
PRIOR_SHA="a469bc7507ab4dc1b822cc4221fb40d6bee85beeb170b888495e7ea47c1a734e"
IDS=("E02","A06","F04")
OVERLAPS={"E02":{"DuoReader/ContinuousReader.swift":"second-final"},"A06":{"DuoReader/PersonalShelf.swift":"second-final","DuoReader/LampSettings.swift":"second-final"},"F04":{}}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def load_manifest():
    raw=Path(__file__).with_name("manifest.json").read_bytes()
    need(sha(raw)==MANIFEST_SHA,"third manifest drift")
    m=json.loads(raw)
    need(tuple(s["id"] for s in m["steps"])==IDS and len(m["actual_second"]["pins"])==84 and len(m["final"])==len(m["initial"])==34,"exact third scope")
    need(len(m["actual_second"]["final"])==30 and len(m["host_checks"])==2 and len(m["source_checks"])==1,"historical and new checks")
    return m
def load(root,ref):
    root=Path(root).resolve()
    raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+PRIOR],timeout=30);p=root/PRIOR
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==sha(raw)==PRIOR_SHA,"second source runner drift")
    spec=importlib.util.spec_from_file_location("verified_second_final",p);previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
    prior,old,base,_,g,first=previous.load(root,ref)
    m=load_manifest()
    for anchor in (m["source_anchor"],m["frozen"],m["actual_second"]["activation"]):g.git(root,"merge-base","--is-ancestor",anchor,ref)
    need(g.git(root,"show","-s","--format=%T",m["frozen"]).decode().strip()==m["frozen_tree"],"frozen third source tree")
    actual=m["actual_second"]
    workflow=g.blob(root,actual["activation"],actual["workflow"])
    need(sha(workflow)==actual["workflow_sha"],"actual second activation workflow drift")
    g.source_input(root,ref,actual["workflow"],actual["workflow_sha"])
    pinblock=workflow.decode().split("          cat > ../inputs <<'END'\n",1)[1].split("          END\n          printf",1)[0]
    pins={}
    for row in pinblock.splitlines():
        match=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",row)
        need(match is not None,"previous actual pin row")
        h,n=match.groups();need(n not in pins,"duplicate historical input");pins[n]=h
    need(pins==actual["pins"],"historical 84 pins")
    for path,h in pins.items():
        g.source_input(root,ref,path,h)
        need(sha(g.blob(root,actual["activation"],path))==h,"historical pin mismatch "+path)
    for path,h in m["new_fixtures"].items():
        g.source_input(root,ref,path,h)
        need(sha(g.blob(root,m["frozen"],path))==h,"frozen third fixture drift "+path)
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            # Do not rerun second group fixture generation or execution. Only
            # reconstruct their exact actual source and verify historical pins.
            initial,final=base.reconstruct(rr,rf,fixture_bytes=False)
            need(initial==actual["initial"] and {n:sha(b) for n,b in final.items()}==actual["final"],"exact actual final30 source")
            seen={n:"second-final" for n in final}
            with tempfile.TemporaryDirectory(prefix="third-layer-check-") as t:
                work=Path(t);tree=work/"tree";tree.mkdir();patch=work/"candidate.patch"
                for n,b in final.items():
                    p=tree/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
                for step in m["steps"]:
                    raw=g.source_input(rr,rf,step["path"],step["sha256"])
                    need(sha(g.blob(rr,m["frozen"],step["path"]))==step["sha256"],"frozen ordered patch drift")
                    patch.write_bytes(raw)
                    names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(patch)).split(b"\0") if x}
                    need(names==set(step["pre"])==set(step["post"]),"third patch scope")
                    overlap={n:seen[n] for n in names if n in seen}
                    need(overlap==step["overlap"]==OVERLAPS[step["id"]],"exact ordered overlap")
                    for n in names:
                        p=tree/n
                        if n not in seen:
                            raw=g.blob(rr,m["base"],n,True)
                            initial[n]=None if raw is None else sha(raw)
                            if raw is not None:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o644)
                        current=sha(g.regular(p)) if p.exists() else None
                        need(current==step["pre"][n],"third preimage "+n)
                        seen[n]=step["id"]
                    g.git(tree,"apply","--check","--whitespace=error",str(patch));g.git(tree,"apply","--whitespace=error",str(patch))
                    for n,h in step["post"].items():
                        p=tree/n;raw=g.regular(p)
                        need(stat.S_IMODE(p.lstat().st_mode)==0o644 and sha(raw)==h,"third postimage "+n)
                        final[n]=raw
                need({str(p.relative_to(tree)) for p in tree.rglob("*") if p.is_file() or p.is_symlink()}==set(final),"exact 34 output paths")
            need(initial==m["initial"] and {n:sha(b) for n,b in final.items()}==m["final"],"exact final third pins")
            return initial,final
    return prior,old,Overlay(),m,g,first
def source_checks(root,m):
    check=m["source_checks"][0]
    # Exact existing four-source-state tests, not a new mock store or UI.
    p=sp.run([sys.executable,"-B",str(root/check["script"]),str(root),"-v"],cwd=root,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=120)
    sys.stdout.buffer.write(p.stdout);sys.stdout.flush()
    need(p.returncode==0 and re.search(rb"(?m)^Ran 4 tests? in ",p.stdout) is not None and p.stdout.decode(errors="replace").splitlines().count("OK")==1,"F04 exact four source checks failed")
    print("THIRD_F04_SOURCE_ONLY PASS",flush=True)
