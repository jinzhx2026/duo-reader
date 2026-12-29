#!/usr/bin/env python3
"""Pure disposable test-source generation only. No writes, native or App."""
import ast,dataclasses,hashlib,json,pathlib,sys,types
R=json.loads(pathlib.Path(__file__).with_name("recipe.json").read_bytes())
root=pathlib.Path(sys.argv[1])
def need(ok,why):
    if not ok:raise ValueError(why)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
src={}
for p,h in R["pins"].items():
    src[p]=(root/p).read_bytes().decode("utf-8","strict")
    need(blob(src[p])==h,"pin "+p)
def assigned(tree,name):
    nodes=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    need(len(nodes)==1,"assign "+name);return nodes[0].value
matrix_path="ci/share-format-matrix/matrix.py";tree=ast.parse(src[matrix_path])
# Execute only the exact pinned pure source generators. No module imports,
# no runner functions, no path writes or subprocess.
@dataclasses.dataclass(frozen=True)
class Spec:
    filename:str
    title:str
    author:str
    digest:str
    identifiers:tuple
    read_marks:tuple
specs=assigned(tree,"SPECS");need(isinstance(specs,ast.Dict),"SPECS dict")
env={"Spec":Spec,"DEFAULT_AUTHOR":ast.literal_eval(assigned(tree,"DEFAULT_AUTHOR")),"tuple":tuple,"range":range}
for k,v in zip(specs.keys,specs.values):
    fmt=ast.literal_eval(k)
    if fmt=="txt":continue
    env.setdefault("SPECS",{})[fmt]=eval(compile(ast.Expression(v),matrix_path,"eval"),{"__builtins__":{}},env)
smoke=types.SimpleNamespace(MARKS=ast.literal_eval(assigned(ast.parse(src["ci/share-route-draft/share_native.py"]),"MARKS")))
# need is identical fail-closed assertion semantics, not a runtime fixture stub.
env.update({"hashlib":hashlib,"Path":pathlib.Path,"need":need,"PINS":ast.literal_eval(assigned(tree,"PINS")),"__file__":str(root/matrix_path),"smoke":smoke})
for name in ("replace","rewrite_test","marks"):
    n=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name==name]
    need(len(n)==1,"pure function "+name)
    exec(compile(ast.Module(body=n,type_ignores=[]),matrix_path,"exec"),env)
reader=ast.literal_eval(assigned(ast.parse(src["ci/duo-files-picker-draft/picker_prepare.py"]),"READER_ROOT"))
save=src["ci/share-persistence-draft/save_root.swift.txt"].split("    private func verifyOriginalSource(")
need(len(save)==2,"save helper boundary")
def apply(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["after"],e["before"]) if rev else (e["before"],e["after"])
        need(a and s.count(a)==e.get("count",1),"unique exact edit "+a[:70])
        s=s.replace(a,b)
    return s
for fmt,f in R["formats"].items():
    prior=env["rewrite_test"](src["ci/share-route-draft/NativeShareTests.swift"],fmt)
    need(blob(prior)==f["input_sha"],"prior generation "+fmt)
    need(f["edits"][0]["after"]==reader+save[0],"exact semantic helpers")
    out=apply(prior,f["edits"])
    need(blob(out)==f["output_sha"] and apply(out,f["edits"],True)==prior,"post/inverse "+fmt)
    for t in R["controls"]:need(t in out," missing "+t)
    for t in R["forbidden"]:need(t not in out," forbidden "+t)
    for route in ("share","open"):
        marks=list(env["marks"](route,fmt));need(marks.count("export")==1 and marks.count("save")==1 and "save-root" not in marks,"prior markers")
        delta=list(marks);delta.insert(delta.index("export")+1,"save-root")
        need(delta.index("export")<delta.index("save-root")<delta.index("save") and [x for x in delta if x!="save-root"]==marks,"ordered delta")
print("Nine input pins; three actual pure matrix source generations and reversible readiness replays; 69 source controls and six ordered-marker projections; no native.")
