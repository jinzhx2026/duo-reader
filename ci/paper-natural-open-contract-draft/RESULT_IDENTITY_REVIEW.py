"""Dormant paper test evidence parser review. No real xcresult claimed.
Flat enumeration shape is recorded; the result tree below is synthetic until
the exact Xcode 27.3 producer can be checked on the same admitted Mac.
"""
import json

TARGET = "DuoReaderUITests"
CASE = "ShelfAtlasTests/testShelfNaturalOpen"
WANTED = TARGET + "/" + CASE + "()"

def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate object key")
        obj[key] = value
    return obj

def require(ok):
    if not ok:
        raise ValueError("natural-open proof not admitted")

def enum(raw):
    d = json.loads(raw, object_pairs_hook=unique_pairs)
    require(type(d) is dict and set(d) == {"errors", "values"} and d["errors"] == [])
    require(type(d["values"]) is list and len(d["values"]) == 1)
    v = d["values"][0]
    require(type(v) is dict and set(v) == {"enabledTests", "disabledTests", "testPlan"})
    require(v["testPlan"] == "DuoReader" and v["enabledTests"] == [{"identifier": WANTED}])
    require(type(v["disabledTests"]) is list)
    disabled = []
    for row in v["disabledTests"]:
        require(type(row) is dict and set(row) == {"identifier"} and type(row["identifier"]) is str)
        k = row["identifier"]
        require(k not in (WANTED, WANTED[:-2]) and k not in disabled)
        disabled.append(k)

def hypothetical_result(summary_raw, tree_raw):
    s = json.loads(summary_raw, object_pairs_hook=unique_pairs)
    d = json.loads(tree_raw, object_pairs_hook=unique_pairs)
    require(type(s) is dict and type(d) is dict and s.get("result") == "Passed")
    require(all(type(s.get(k)) is int and s[k] == 1 for k in ["totalTestCount", "passedTests"]))
    require(all(k not in s or (type(s[k]) is int and s[k] == 0)
                for k in ["failedTests", "skippedTests", "retriedTests", "expectedFailures"]))
    cases = []
    def visit(nodes, owner=None, depth=0):
        require(type(nodes) is list and len(nodes) <= 100 and depth <= 12)
        for n in nodes:
            require(type(n) is dict and type(n.get("nodeType")) is str)
            kind = n["nodeType"]
            current = owner
            kids = n.get("children", [])
            if kind == "Unit test bundle":
                require(owner is None and type(n.get("name")) is str)
                current = n["name"]
            if kind == "Test Case":
                require(kids == [])
                cases.append((current, n.get("nodeIdentifier"), n.get("result")))
            visit(kids, current, depth+1) if kids != [] else None
    visit(d.get("testNodes"))
    require(len(cases) == 1)
    bundle, selector, status = cases[0]
    require(bundle == TARGET and selector in (CASE, CASE+"()") and status == "Passed")

def self_check():
    def expect(fn, args, good):
        try:
            fn(*args)
        except ValueError:
            if good:
                raise
        else:
            require(good)
    flat = {"enabledTests":[{"identifier":WANTED}], "disabledTests":[], "testPlan":"DuoReader"}
    def er(v):
        return json.dumps({"errors":[],"values":[v]})
    e = er(flat)
    for raw,good in [(e,True),(e.replace('"errors": []','"errors": [], "errors": []'),False),
        (er(dict(flat,testPlan="DuoReader 27.3")),False),
        (er(dict(flat,disabledTests=[{"identifier":WANTED[:-2]}])),False),
        (er(dict(flat,enabledTests=flat["enabledTests"]*2)),False),
        (er(dict(flat,disabledTests=[[]])),False)]:
        expect(enum,(raw,),good)
    s={"result":"Passed","totalTestCount":1,"passedTests":1}
    c={"nodeType":"Test Case","nodeIdentifier":CASE,"result":"Passed"}
    owner={"nodeType":"Unit test bundle","name":TARGET,"children":[c]}
    foreign={"nodeType":"Unit test bundle","name":"OtherTests","children":[c]}
    def rr(*v): return json.dumps({"testNodes":list(v)})
    for summary,tree,good in [(s,rr(owner),True),(dict(s,totalTestCount=True),rr(owner),False),
        (dict(s,skippedTests=1),rr(owner),False),(s,rr(foreign),False),
        (s,rr(dict(owner,children=[foreign])),False),
        (s,rr(dict(owner,children=[c,c])),False),
        (s,rr(dict(owner,children=[dict(c,result="Skipped")])),False)]:
        expect(hypothetical_result,(json.dumps(summary),tree),good)
    print("13 synthetic input checks passed; real xcresult shape still unverified")

if __name__ == "__main__":
    self_check()
