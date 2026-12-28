import json, sys
from pathlib import Path

target = "DuoReaderUITests"
case = "ShelfAtlasTests/testShelfNaturalOpen"

def check(ok):
    if not ok:
        raise ValueError("Missing, unexpected, repeated or unsuccessful natural-open test")

def verify_enum(data):
    check(not data.get("errors"))
    values = data["values"]
    check(type(values) is list and len(values) == 1)
    value = values[0]
    if isinstance(value, dict):
        check(value.get("name") == target and not value.get("errors"))
        children = value["children"]
        check(type(children) is list and len(children) == 1)
        value = children[0]
        if isinstance(value, dict):
            check(not value.get("children"))
            value = value["name"]
        check(value in (case, case+"()", target+"/"+case, target+"/"+case+"()"))
    else:
        check(value in (target+"/"+case, target+"/"+case+"()"))

def verify_result(summary, data):
    check(summary["result"] == "Passed" and summary["totalTestCount"] == summary["passedTests"] == 1)
    def walk(nodes, bound=False):
        for n in nodes:
            kind = n["nodeType"]
            here = bound or (kind == "Unit test bundle" and n["name"] == target)
            if kind == "Test Case":
                yield n, here
            yield from walk(n.get("children", []), here)
    (node, bound), = walk(data["testNodes"])
    check(bound and node["result"] == "Passed" and node["nodeIdentifier"] in (case,case+"()"))

if __name__ == "__main__":
    def read(name):
        return json.loads(Path(name+".json").read_text())
    if sys.argv[1:] == ["enumerate"]:
        verify_enum(read("enumerated"))
    else:
        check(sys.argv[1:] == ["result"])
        verify_result(read("summary"), read("cases"))
    print("Exactly one natural-open case:", sys.argv[1])
