# App-free fixture checks, not actual XCTest results or media.
import copy, importlib.util, json, pathlib, subprocess, sys, tempfile
spec=importlib.util.spec_from_file_location("outer_case", pathlib.Path(__file__).with_name("outer_case.py"))
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
wanted=m.target+"/"+m.case+"()"
enum={"errors":[],"values":[{"testPlan":"DuoReader","enabledTests":[{"identifier":wanted}],"disabledTests":[]}]}
summary={"result":"Passed","totalTestCount":1,"passedTests":1,"failedTests":0,"skippedTests":0}
cases={"testNodes":[{"nodeType":"Unit test bundle","name":m.target,"children":[{"nodeType":"Test Suite","name":"ShelfAtlasTests","children":[{"nodeType":"Test Case","nodeIdentifier":m.case+"()","result":"Passed"}]}]}]}
checks=0
def ok(fn):
    global checks
    fn(); checks+=1
def deny(fn):
    global checks
    try: fn()
    except (ValueError, KeyError, TypeError, AttributeError): checks+=1; return
    raise AssertionError("invalid input accepted")
ok(lambda:m.verify_enum(enum))
ok(lambda:m.verify_result(summary,cases))
for key, val in [("totalTestCount",True),("passedTests",False),("skippedTests",1),("failedTests",1),("expectedFailures",1),("result","Failed")]:
    altered={**summary,key:val}; deny(lambda:m.verify_result(altered,cases))
for key, val in [("testPlan","Other"),("enabledTests",[]),("disabledTests",[{"identifier":wanted}])]:
    v=copy.deepcopy(enum); v["values"][0][key]=val; deny(lambda:m.verify_enum(v))
for mutation in ["duplicate","foreign bundle","foreign suite","wrong method","skipped","failed","malformed"]:
    v=copy.deepcopy(cases); bundle=v["testNodes"][0]; suite=bundle["children"][0]; node=suite["children"][0]
    if mutation=="duplicate": suite["children"].append(copy.deepcopy(node))
    elif mutation=="foreign bundle": bundle["name"]="WrongUITests"
    elif mutation=="foreign suite": suite["name"]="WrongSuite"
    elif mutation=="wrong method": node["nodeIdentifier"]="ShelfAtlasTests/testShelfNaturalOpen()"
    elif mutation=="skipped": node["result"]="Skipped"
    elif mutation=="failed": bundle["result"]="Failed"
    elif mutation=="malformed": suite["children"]={}
    deny(lambda:m.verify_result(summary,v))
with tempfile.TemporaryDirectory() as tmp:
    p=pathlib.Path(tmp); s=pathlib.Path(__file__).with_name("outer_case.py").resolve()
    (p/"enumerated.json").write_text(json.dumps(enum),encoding="utf-8")
    def run(): return subprocess.run([sys.executable,"-I","-B",str(s),"enumerate"],cwd=p,capture_output=True).returncode
    assert run()==0; checks+=1
    (p/"enumerated.json").write_text('{"errors":[],"errors":[],"values":[]}',encoding="utf-8")
    assert run()!=0; checks+=1
assert checks==20, checks
print("P0_OUTER_RESULT_CONTROLS=20")
