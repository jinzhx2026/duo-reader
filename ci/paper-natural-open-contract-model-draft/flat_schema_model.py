#!/usr/bin/env python3
"""Synthetic model using publicly described Xcode 27.3 flat plan shape.
No input file, real trace, xcresult, workflow invocation or admission action.
"""
import copy
import json
TARGET="DuoReaderUITests"
CASE="ShelfAtlasTests/testShelfNaturalOpen"
WANTED=TARGET+"/"+CASE+"()"

def require(ok):
    if not ok: raise ValueError("rejected")
def accepts(fn,*args):
    try:
        fn(*args)
        return True
    except (ValueError,TypeError,KeyError,AttributeError):
        return False

# Exact decoded-object predicate model of fc3feb121 paper_case.py 44c1bd22.
def enum(data):
    require(set(data)=={"errors","values"} and data["errors"]==[])
    (v,)=data["values"]
    require(set(v)=={"enabledTests","disabledTests","testPlan"} and v["testPlan"]=="DuoReader")
    require(v["enabledTests"]==[{"identifier":WANTED}])
    disabled=v["disabledTests"]
    require(type(disabled) is list and all(set(x)=={"identifier"} and type(x["identifier"]) is str
            and x["identifier"] not in (WANTED,WANTED[:-2]) for x in disabled))

def no_duplicate_keys(pairs):
    d={}
    for k,v in pairs:
        require(k not in d)
        d[k]=v
    return d

def decode_and_check(text,strict=False):
    enum(json.loads(text,object_pairs_hook=no_duplicate_keys if strict else None))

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

def controls():
    # 101 generated names; number matches public summary, values are synthetic.
    v={"testPlan":"DuoReader","enabledTests":[{"identifier":WANTED}],
       "disabledTests":[{"identifier":f"SyntheticTests/testOther{i}()"} for i in range(101)]}
    base={"errors":[],"values":[v]}
    def case(name,fn,args,wanted):
        require(accepts(fn,*args)==wanted)
        print("PASS",name)
    case("observed plan shape synthetic",enum,(base,),True)
    for ident in (WANTED,WANTED[:-2]):
        d=copy.deepcopy(base);d["values"][0]["disabledTests"].append({"identifier":ident})
        case("contradictory disabled "+ident,enum,(d,),False)
    d=copy.deepcopy(base);d["values"][0]["enabledTests"].append({"identifier":"Synthetic/testOther()"})
    case("second enabled method",enum,(d,),False)
    d=copy.deepcopy(base);d["values"][0]["testPlan"]="Other"
    case("wrong plan name",enum,(d,),False)
    case("nonempty error",enum,({"errors":["synthetic"],"values":[v]},),False)
    case("old guessed name/children intentionally rejected",enum,({"errors":[],"values":[{"name":TARGET,"children":[{"name":CASE}]}]},),False)
    duplicate='{"errors":["synthetic"],"errors":[],"values":'+json.dumps([v])+'}'
    case("duplicate raw root JSON key permissive parser accepts",decode_and_check,(duplicate,False),True)
    case("duplicate raw root JSON key strict model rejects",decode_and_check,(duplicate,True),False)
    case("clean JSON strict model accepts",decode_and_check,(json.dumps(base),True),True)
    s={"result":"Passed","totalTestCount":1,"passedTests":1}
    leaf={"nodeType":"Test Case","nodeIdentifier":CASE,"result":"Passed"}
    tree={"testNodes":[{"nodeType":"Unit test bundle","name":TARGET,"children":[leaf]}]}
    case("exact result baseline",result,(s,tree,True),True)
    bad={**s,"totalTestCount":True,"passedTests":True}
    case("bool counts current accepts",result,(bad,tree,False),True)
    case("bool counts strict rejects",result,(bad,tree,True),False)
    wrong={"testNodes":[{"nodeType":"Unit test bundle","name":TARGET,"children":[{"nodeType":"Unit test bundle","name":"Other","children":[leaf]}]}]}
    case("nearest bundle wrong current accepts",result,(s,wrong,False),True)
    case("nearest bundle wrong strict rejects",result,(s,wrong,True),False)

if __name__=="__main__":
    controls()
