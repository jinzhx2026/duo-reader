import ast, subprocess as sp, sys
from pathlib import Path
p=Path(__file__).resolve().with_name("trace.py")
parsed=ast.parse(p.read_text())
calls=[x for x in ast.walk(parsed) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=="call"]
expected={
 "control-head":30,"control-clean":30,"prepare":30,"xcode":30,"sdk":30,
 "init":30,"one-fetch":120,"pin":30,"tree":30,"checkout":30,"spec":30,
 "extract":60,"generator-version":30,"control-generate-only":90,"variant-generate-only":90,"pbx":30,
}
actual={x.args[0].value:x.args[1].value for x in calls if isinstance(x.args[0],ast.Constant)}
assert actual==expected
other=[x for x in calls if not isinstance(x.args[0],ast.Constant)]
assert len(other)==1 and ast.unparse(other[0].args[0])=="n + '-json'" and other[0].args[1].value==30
assert [x.args[0].value for x in calls if len(x.args)>4 and ast.unparse(x.args[-1])=="genenv"]==["control-generate-only","variant-generate-only"]
s=p.read_text()
assert s.count('USER="duo_build"')==1 and "os.environ" not in s
assert all(x not in s for x in ("simctl","build-for-testing","resolvePackageDependencies","swift package","/usr/bin/id"))
assert s.count('GIT_ALLOW_PROTOCOL="https"')==1 and s.count('"fetch"')==1
assert s.count('time.monotonic()+310')==1
r=sp.run([sys.executable,"-I","-B",str(p)],capture_output=True,text=True,timeout=5)
assert r.returncode==1 and r.stdout=="E02_XCODEGEN_HOST_BLOCKED\n" and not r.stderr
print("E02_XCODEGEN_TRACE_FIXED_PHASE_USER_SCOPE_OK")
