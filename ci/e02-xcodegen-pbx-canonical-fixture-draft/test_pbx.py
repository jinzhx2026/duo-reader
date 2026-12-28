from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from pbx_gate import check, ScopeError
scratch=TemporaryDirectory()
canonical=Path(scratch.name).resolve(strict=True)
root=canonical/"project"
package=canonical/"ZIPFoundation"
base={"objectVersion":"60","rootObject":"R","objects":{
 "R":{"isa":"PBXProject","mainGroup":"G","packageReferences":["P"],"targets":["T","S"]},
 "P":{"isa":"XCRemoteSwiftPackageReference","repositoryURL":"https://github.com/weichsel/ZIPFoundation.git","requirement":{"kind":"exactVersion","version":"0.9.19"}},
 "G":{"isa":"PBXGroup","children":["F"]},
 "T":{"isa":"PBXNativeTarget","name":"DuoReader","packageProductDependencies":["D"],"buildPhases":["B"]},
 "S":{"isa":"PBXNativeTarget","name":"BookShare"},
 "D":{"isa":"XCSwiftPackageProductDependency","productName":"ZIPFoundation","package":"P"},
 "B":{"isa":"PBXSourcesBuildPhase","files":["Q"]},
 "Q":{"isa":"PBXBuildFile","fileRef":"F"},
 "F":{"isa":"PBXFileReference","path":"SpreadReader.swift"}}}
candidate=deepcopy(base); obj=candidate["objects"]
obj["P"]={"isa":"XCLocalSwiftPackageReference","relativePath":"../ZIPFoundation"}
obj["N"]={"isa":"PBXFileReference","name":"ZIPFoundation","sourceTree":"SOURCE_ROOT","lastKnownFileType":"folder","path":"../ZIPFoundation"}
obj["G"]["children"].append("N"); del obj["D"]["package"]
check(base,candidate,root,package)
# Model Darwin's lexical /tmp alias without touching the machine /tmp.
lexical=canonical/"lexical-tmp"
lexical.symlink_to(canonical,target_is_directory=True)
try: check(base,candidate,lexical/"project",lexical/"ZIPFoundation")
except ScopeError: pass
else: raise AssertionError("uncanonicalized Darwin-style fixture input accepted")
check(base,candidate,lexical.resolve(strict=True)/"project",lexical.resolve(strict=True)/"ZIPFoundation")
# The graph comparison is independent of generated object IDs.
def rename(v):
    if isinstance(v,dict): return {k:rename(x) for k,x in v.items()}
    if isinstance(v,list): return [rename(x) for x in v]
    return "new"+v if isinstance(v,str) and v in obj else v
renamed=rename(candidate); renamed["objects"]={"new"+k:rename(v) for k,v in obj.items()}
check(base,renamed,root,package)
for mutate in (
 lambda o:o["B"]["files"].append("N"),
 lambda o:o["S"].update(packageProductDependencies=["D"]),
 lambda o:o["F"].update(path="Other.swift"),
 lambda o:o["T"].update(buildSettings={"CODE_SIGNING_ALLOWED":"YES"}),
 lambda o:o["P"].update(relativePath="../Other"),
 lambda o:o["P"].update(isa="XCRemoteSwiftPackageReference"),
 lambda o:o["G"]["children"].append("N"),
):
    bad=deepcopy(candidate); mutate(bad["objects"])
    try: check(base,bad,root,package)
    except ScopeError: pass
    else: raise AssertionError("unexpected graph change accepted")
print("E02_PBX_SYNTHETIC_GRAPH_POSITIVE_AND_NEGATIVES_OK")
