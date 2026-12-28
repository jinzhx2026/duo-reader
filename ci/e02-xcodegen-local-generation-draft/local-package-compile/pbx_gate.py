"""Exact structural equivalence modulo XcodeGen's documented local-package envelope."""
import copy, json, sys
from pathlib import Path

class ScopeError(Exception): pass
def require(ok):
    if not ok: raise ScopeError("PBX source/settings or package envelope mismatch")
def one(seq):
    xs=list(seq); require(len(xs)==1); return xs[0]
def refs(value, needle):
    if isinstance(value,dict): return sum(refs(v,needle) for v in value.values())
    if isinstance(value,list): return sum(refs(v,needle) for v in value)
    return int(value==needle)

def strip(doc, local, project_root, checkout):
    doc=copy.deepcopy(doc); objects=doc["objects"]; root=objects[doc["rootObject"]]
    require(root["isa"]=="PBXProject")
    kind="XCLocalSwiftPackageReference" if local else "XCRemoteSwiftPackageReference"
    ref=one(k for k,v in objects.items() if v["isa"]==kind)
    require(not any(v["isa"]==("XCRemoteSwiftPackageReference" if local else "XCLocalSwiftPackageReference") for v in objects.values()))
    require(root.pop("packageReferences")==[ref])
    package=objects.pop(ref)
    if local:
        require(set(package)=={"isa","relativePath"} and (project_root/package["relativePath"]).resolve()==checkout)
        nav=one(k for k,v in objects.items() if v.get("isa")=="PBXFileReference" and
                v.get("sourceTree")=="SOURCE_ROOT" and v.get("lastKnownFileType")=="folder" and
                v.get("name")==checkout.name and (project_root/v.get("path","")).resolve()==checkout)
        require(set(objects[nav])=={"isa","sourceTree","lastKnownFileType","name","path"})
        require(refs(objects,nav)==1)
        objects[root["mainGroup"]]["children"].remove(nav)
        del objects[nav]
    else:
        require(package=={"isa":kind,"repositoryURL":"https://github.com/weichsel/ZIPFoundation.git",
                         "requirement":{"kind":"exactVersion","version":"0.9.19"}})
    product=one(k for k,v in objects.items() if v.get("isa")=="XCSwiftPackageProductDependency")
    obj=objects[product]
    if not local: require(obj.pop("package")==ref)
    require(obj=={"isa":"XCSwiftPackageProductDependency","productName":"ZIPFoundation"})
    app=one(v for v in objects.values() if v.get("isa")=="PBXNativeTarget" and v.get("name")=="DuoReader")
    require(app["packageProductDependencies"]==[product])
    require(all(product not in v.get("packageProductDependencies",[]) for v in objects.values() if v is not app))
    require(refs(objects,ref)==0)
    return doc

def equal_graph(a,b):
    aa,bb=a.pop("objects"),b.pop("objects")
    forward,reverse={},{}
    def eq(x,y):
        require(type(x) is type(y))
        if isinstance(x,dict):
            require(x.keys()==y.keys())
            for key in x: eq(x[key],y[key])
        elif isinstance(x,list):
            require(len(x)==len(y))
            for vx,vy in zip(x,y): eq(vx,vy)
        elif isinstance(x,str) and (x in aa or y in bb):
            require(x in aa and y in bb)
            if x in forward or y in reverse: require(forward.get(x)==y and reverse.get(y)==x)
            else:
                forward[x]=y; reverse[y]=x
                eq(aa[x],bb[y])
        else: require(x==y)
    eq(a,b)
    require(set(forward)==set(aa) and set(reverse)==set(bb))

def check(a,b,root,checkout):
    equal_graph(strip(a,False,root,checkout),strip(b,True,root,checkout))

if __name__=="__main__":
    try:
        x,y,root,pkg=map(Path,sys.argv[1:])
        check(json.loads(x.read_text()),json.loads(y.read_text()),root.resolve(strict=True),pkg.resolve(strict=True))
        print("E02_XCODEGEN_PBX_LOCAL_PACKAGE_ENVELOPE_ONLY_OK")
    except (ScopeError,KeyError,ValueError,TypeError,OSError):
        sys.exit("E02_XCODEGEN_PBX_SCOPE_FAILED")
