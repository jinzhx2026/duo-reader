#!/usr/bin/env python3
"""Synthetic-only review of closed-Duo test identity and host handshake.
No log/video/file reader, Xcode, workflow action or actual receipt admission.
"""
import copy
import math

TARGET="DuoReaderUITests"
CASE="ShelfAtlasTests/testShelfNaturalOpen"

def require(ok):
    if not ok: raise ValueError("rejected")
def ensure(fn,*args):
    try:
        fn(*args)
        return True
    except (ValueError,TypeError,KeyError,AttributeError):
        return False

# Model of owner paper_case.py blob 826150ed... L10–35, current explicit shapes.
def enum(data,strict=False):
    require(not data.get("errors"))
    values=data["values"]
    require(type(values) is list and len(values)==1)
    value=values[0]
    if isinstance(value,dict):
        require(value.get("name")==TARGET and not value.get("errors"))
        children=value["children"]
        require(type(children) is list and len(children)==1)
        value=children[0]
        if isinstance(value,dict):
            require(not value.get("children") and (not strict or not value.get("errors")))
            value=value["name"]
        require(value in (CASE, CASE+"()",TARGET+"/"+CASE,TARGET+"/"+CASE+"()"))
    else:
        require(value in (TARGET+"/"+CASE,TARGET+"/"+CASE+"()"))

def result(summary,data,strict=False):
    if strict:
        require(type(summary["totalTestCount"]) is int and type(summary["passedTests"]) is int)
    require(summary["result"]=="Passed" and summary["totalTestCount"]==summary["passedTests"]==1)
    def walk(nodes,bound=False):
        for n in nodes:
            kind=n["nodeType"]
            here=(n["name"]==TARGET if kind=="Unit test bundle" else bound) if strict else (
                bound or (kind=="Unit test bundle" and n["name"]==TARGET))
            if kind=="Test Case": yield n,here
            yield from walk(n.get("children",[]),here)
    (node,bound),=walk(data["testNodes"])
    require(bound and node["result"]=="Passed" and node["nodeIdentifier"] in (CASE,CASE+"()"))

# Model of record_shelf76.py blob 20f2c5a6... check_opening L225–237.
def opening(raw,since,clips,strict=False):
    phases=[c for c in clips if c["clip"]=="02-book" and c["epoch"]>=since]
    require([c["phase"] for c in phases]==["request","ready","released","result","stop"])
    expected=["picked","opening","fold-back","expanding","reading"]
    rows=[line.split("\t",3) for line in raw.splitlines() if line]
    seen=[(int(pid),float(uptime),float(epoch),tag) for pid,uptime,epoch,tag in rows
          if float(epoch)>=since and tag in expected+["withdraw","spread-fit","returned"]]
    require([r[3] for r in seen]==expected and len({r[0] for r in seen})==1)
    require(all(a[1]<b[1] and a[2]<=b[2] for a,b in zip(seen,seen[1:])) and
            phases[2]["epoch"]<=seen[0][2]<=seen[-1][2]<=phases[3]["epoch"])
    # Candidate supplementary MODEL: only host-clock order and finite values.
    # No frame PTS mapping or assumed calibration to runner epoch.
    if strict:
        require(all(type(c["epoch"]) in (int,float) and math.isfinite(c["epoch"]) for c in phases))
        require(all(a["epoch"]<=b["epoch"] for a,b in zip(phases,phases[1:])))
        require(all(math.isfinite(r[1]) and math.isfinite(r[2]) for r in seen))

def run_controls():
    flat={"values":[TARGET+"/"+CASE]}
    grouped={"values":[{"name":TARGET,"children":[{"name":CASE}]}]}
    summary={"result":"Passed","totalTestCount":1,"passedTests":1}
    leaf={"nodeType":"Test Case","nodeIdentifier":CASE,"result":"Passed"}
    tree={"testNodes":[{"nodeType":"Unit test bundle","name":TARGET,"children":[leaf]}]}
    def case(name,fn,args,expected_old,expected_new):
        require(ensure(fn,*args,False)==expected_old)
        require(ensure(fn,*args,True)==expected_new)
        print("PASS",name)
    case("flat enumerated case",enum,(flat,),True,True)
    case("grouped enumerated case",enum,(grouped,),True,True)
    case("single passed exact target result",result,(summary,tree),True,True)
    error=copy.deepcopy(grouped); error["values"][0]["children"][0]["errors"]=["bad"]
    case("errored leaf accepted by old model",enum,(error,),True,False)
    case("boolean counts accepted by old model",result,({**summary,"totalTestCount":True,"passedTests":True},tree),True,False)
    wrong=copy.deepcopy(tree); wrong["testNodes"][0]["children"]=[{"nodeType":"Unit test bundle","name":"Other","children":[leaf]}]
    case("wrong nearest bundle accepted by old model",result,(summary,wrong),True,False)
    case("empty enumeration still fails",enum,({"values":[]},),False,False)
    case("wrong test still fails",result,(summary,{"testNodes":[{"nodeType":"Unit test bundle","name":TARGET,"children":[{**leaf,"nodeIdentifier":"Other"}]}]}),False,False)
    phases=[dict(clip="02-book",phase=p,epoch=e) for p,e in zip(["request","ready","released","result","stop"],[10,11,20,30,31])]
    raw="\n".join(f"1\t{i+1}\t{21+i}\t{tag}" for i,tag in enumerate(["picked","opening","fold-back","expanding","reading"]))
    case("coherent host order",opening,(raw,0,phases),True,True)
    m=copy.deepcopy(phases); m[1]["epoch"]=9
    case("ready time before request accepted by old model",opening,(raw,0,m),True,False)
    m=copy.deepcopy(phases); m[4]["epoch"]=29
    case("stop time before result accepted by old model",opening,(raw,0,m),True,False)
    case("milestones outside release/result still fail",opening,(raw.replace("\t21\t","\t19\t"),0,phases),False,False)

if __name__=="__main__":
    run_controls()
