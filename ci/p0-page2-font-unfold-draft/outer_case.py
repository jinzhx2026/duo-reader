import json, sys
from pathlib import Path

target = "DuoReaderUITests"
case = "ShelfAtlasTests/testShelfPage2FontOuter"
clip = "p0-font-cover"

def check(ok):
    if not ok:
        raise ValueError("Missing, unexpected, repeated or unsuccessful outer-font test")

def verify_enum(data):
    check(set(data)=={"errors","values"} and data["errors"]==[])
    (v,) = data["values"]
    check(set(v)=={"enabledTests","disabledTests","testPlan"} and v["testPlan"]=="DuoReader")
    wanted=target+"/"+case+"()"
    check(v["enabledTests"]==[{"identifier":wanted}])
    disabled=v["disabledTests"]
    check(type(disabled) is list and all(set(x)=={"identifier"} and type(x["identifier"]) is str and x["identifier"] not in (wanted,wanted[:-2]) for x in disabled))

def verify_result(summary, data):
    check(type(summary) is dict and type(data) is dict)
    check(summary["result"] == "Passed" and all(type(summary[k]) is int and summary[k] == 1 for k in ("totalTestCount", "passedTests")))
    check(all(type(summary[k]) is int and summary[k] == 0 for k in ("failedTests", "skippedTests", "expectedFailures") if k in summary))
    def walk(nodes, bundle=None, suite=None):
        check(type(nodes) is list)
        for n in nodes:
            check(type(n) is dict and type(n.get("nodeType")) is str)
            kind = n["nodeType"]
            b, s = bundle, suite
            if "result" in n:
                check(n["result"] == "Passed")
            if kind == "Unit test bundle":
                b, s = n.get("name"), None
            if kind == "Test Suite":
                s = n.get("name")
            if kind == "Test Case":
                check(n.get("children", []) == [])
                yield n, b, s
            yield from walk(n.get("children", []), b, s)
    ((node, b, s),) = tuple(walk(data["testNodes"]))
    check(b == target and s == "ShelfAtlasTests" and node["result"] == "Passed" and node["nodeIdentifier"] in (case, case + "()"))

def strict_pairs(rows):
    d = {}
    for k, v in rows:
        check(k not in d)
        d[k] = v
    return d

def read(name):
    return json.loads(Path(name + ".json").read_text(encoding="utf-8"), object_pairs_hook=strict_pairs, parse_constant=lambda _: check(False))

if __name__ == "__main__":
    if sys.argv[1:] == ["enumerate"]:
        verify_enum(read("enumerated"))
    else:
        check(sys.argv[1:] == ["result"])
        verify_result(read("summary"), read("cases"))
    print("Exactly one outer-font case:", sys.argv[1])
