"""Exact cover-only formal-source and precreate generic build audit."""
import base64
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import stat
import subprocess as sp
import types

FORMAL="1cede001a6f0767e31b81f4980e47b206ff31c60"
BASE="94aef0edf56481efbd7af4a327e3236b6281353f"
TREE="29ffeb892b8a27c983fc40f5fb26979500013014"
PREMAP="d91097cfd68920604fe813a1b3b94d04522522122fd36ca1dae5ac0f74c4ea30"
POSTMAP="3534533ce7d57d27d1e1d12acb6abf89a952a08eace1d02140a09d4660bbb2f6"
DELTA={"DuoReader/BookPaper.swift":"300d2a1379ac6b1ea9d68ae0e407a1c33cff57ce4e72f06dae92bbe1181d6940",
       "DuoReader/SpineProfile.swift":"d444ef84d0e12acebed20170dbe913ee1b103484b335ff5c10f15646dfc26d66"}
PINS={
 "ci/folded-margin-cover-seam-draft/replay.py":"1482be8bf561d86f667d1fec8053ceb310acf7c3619a316f5cdaaf6a7f2bb1e3",
 "ci/f02-f03-minimal-app-compile-v2-draft/scope.py":"45e4cff3ffc1910035430fa915436092059aa1de1117aab963483328ccee6a0a",
 "ci/archive-live-generated-v5-draft/generated.py":"4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802",
 "ci/strict-swift-filelist-draft/filelist.py":"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d",
 "ci/duo-cover-decoder-owned-draft/owned.py":"285b9d6bb77c27f95bb8534f1c904a5a0a216a7ed0629d2ae5b03b412dec6b36",
}
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def git(repo,*args):
    return sp.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=120,stderr=sp.DEVNULL)
def load(repo,name):
    path=Path(repo).resolve()/name
    need(path.is_file() and path.resolve()==path,"exact support path")
    raw=path.read_bytes()
    need(sha(raw)==PINS[name] and raw==git(repo,"show",BASE+":"+name)==git(repo,"show","HEAD:"+name),"exact support bytes")
    m=types.ModuleType("cover_signed_"+path.stem);m.__file__=str(path)
    # dataclass modules must be registered during execution.
    import sys
    old=sys.modules.get(m.__name__);sys.modules[m.__name__]=m
    try:exec(compile(raw,str(path),"exec"),m.__dict__)
    finally:
        if old is None:sys.modules.pop(m.__name__,None)
        else:sys.modules[m.__name__]=old
    return m
def modules(repo):
    need(git(repo,"rev-parse",BASE+"^{tree}").decode().strip()==TREE,"official source tree")
    git(repo,"merge-base","--is-ancestor",BASE,"HEAD")
    return tuple(load(repo,n) for n in PINS)
def source(repo):
    seam,prior,g,fl,owned=modules(repo)
    rows=prior.source_rows(repo)
    m={n:sha(raw) for n,raw in rows.items()}
    need(len(m)==122 and sum(map(len,rows.values()))==40258155 and sha(canon(m))==PREMAP,"exact formal full map")
    subset={n:rows[n] for n in seam.PINS}
    need({n:sha(raw) for n,raw in subset.items()}==seam.PINS,"exact seam preimages")
    changed=seam.candidate(subset)
    actual={n:sha(raw) for n,raw in changed.items() if raw!=rows[n]}
    need(actual==DELTA,"exact two seam postimages")
    rows.update(changed);m={n:sha(raw) for n,raw in rows.items()}
    need(sha(canon(m))==POSTMAP,"exact candidate full map")
    need({k:len(v) for k,v in prior.targets(m).items()}=={"DuoReader":73,"BookShare":2,"DuoReaderUITests":16},"exact compiler target counts")
    return rows,m
def prepare(repo,out):
    repo=Path(repo).resolve();out=Path(out)
    need(out.is_absolute() and out.resolve()==out and not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),"fresh disjoint source root")
    rows,m=source(repo);out.mkdir(mode=0o700)
    for n,raw in rows.items():
        p=out/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(raw)
        p.chmod(0o644)
    source_guard(repo,out,m);return m
def source_guard(repo,root,m,generated=False):
    need(sha(canon(m))==POSTMAP,"exact source map binding")
    prior=load(repo,list(PINS)[1])
    prior.source_guard(root,m,generated)
    allowed=set(prior.FORMAL)|({"DuoReader.xcodeproj"} if generated else set())
    need({p.name for p in root.iterdir()}==allowed,"unexpected build source root inventory")
    if generated:
        p=root/"DuoReader.xcodeproj";need(p.is_dir() and p.resolve()==p,"unsafe generated project")
def generated(repo,root,m):
    need(sha(canon(m))==POSTMAP,"exact source map binding")
    g=load(repo,list(PINS)[2]);source_guard(repo,root,m,True)
    audit=g.load_audit(repo)
    plists={}
    for n in g.EXPECTED:
        raw=g.regular(root,n,32768);g.plist_bytes(n,raw,audit);plists[n]=g.blob(raw)
    pbx=g.regular(root,"DuoReader.xcodeproj/project.pbxproj",g.MAX_PBX);g.refs(pbx)
    # No fake created-device marker: raw precreate build-only proof.
    return dict(sourceMapSHA256=POSTMAP,plists=plists,pbx=g.blob(pbx))
def list_records(prior,fl,raw,root,derived,target,wanted):
    parsed=fl.records(raw);lines=[x for x in raw.replace(b"\r\n",b"\n").split(b"\n") if x]
    need(len(lines)==len(parsed),"duplicate actual Swift filelist record")
    return prior.list_records(raw,fl,root,derived,target,wanted)
def filelists(repo,root,derived,m):
    need(sha(canon(m))==POSTMAP,"exact source map binding")
    prior=load(repo,list(PINS)[1]);fl=load(repo,list(PINS)[3]);g=load(repo,list(PINS)[2])
    inter=derived/"Build/Intermediates.noindex"
    need(inter.is_dir() and inter.resolve()==inter,"actual compiler intermediates")
    out={}
    import itertools
    for target,wanted in prior.targets(m).items():
        files=list(itertools.islice(inter.rglob(target+".build/Objects-normal/arm64/*.SwiftFileList"),65))
        need(0<len(files)<=64,"bounded compiler filelist inventory")
        expected={os.fsencode(str(root/n)) for n in wanted};matched=[]
        for p in sorted(files):
            raw=fl.regular(p);actual=fl.records(raw)
            if not expected<=actual:continue
            count=list_records(prior,fl,raw,root,derived,target,wanted)
            matched.append((str(p.relative_to(derived)),raw,count))
        need(matched,"missing actual full target list")
        path,raw,count=matched[0]
        out[target]=dict(path=path,raw=g.blob(raw),count=count,matchingSHA256=sorted({sha(x[1]) for x in matched}))
    return out
class UniqueDict(dict):
    def __setitem__(self,key,value):
        need(key not in self,"duplicate plist key");super().__setitem__(key,value)
def artifacts(repo,derived):
    prior=load(repo,list(PINS)[1]);owned=load(repo,list(PINS)[4])
    result=prior.artifacts(derived)
    # Recheck parsed plist/plan against duplicate keys, actual thin arm64 by
    # independent binary header. Bundle plugin may be MH_BUNDLE (8), not MH_EXECUTE.
    plan=plistlib.loads(prior.unpayload(result["plan"]),dict_type=UniqueDict)
    if "TestConfigurations" in plan:
        need(len(plan["TestConfigurations"])==1 and plan["TestConfigurations"][0].get("IsEnabled",True) is True,"sole enabled test configuration")
    for k,(bundle,bid,exe) in prior.BUNDLES.items():
        q=result["binaries"][k];info=plistlib.loads(prior.unpayload(q["info"]),dict_type=UniqueDict)
        need(info["CFBundleIdentifier"]==bid and info["CFBundleExecutable"]==exe,"actual bundle identity")
        raw=owned.regular(derived/q["executable"],owned.MAX_BINARY,execute=True)
        need(sha(raw)==q["binarySHA256"] and len(raw)==q["binaryBytes"],"actual binary drift")
        import struct
        need(len(raw)>=32,"truncated Mach-O")
        magic,cpu,_,kind=struct.unpack_from("<IIII",raw)
        need(magic==0xfeedfacf and cpu==0x0100000c and kind==(8 if k=="xctest" else 2),"actual thin arm64 bundle binary")
    return result
GROUP="com.apple.security.application-groups"
def signature(kind,bid,display,entitlements):
    """Actual codesign output replay contract; not claimed observed on Apple."""
    need(type(display) is bytes and 0<len(display)<=32768,"bounded codesign display")
    lines=display.decode("utf8","strict").splitlines()
    for prefix,want in (("Identifier=",bid),("Signature=","adhoc"),("TeamIdentifier=","not set")):
        found=[x[len(prefix):] for x in lines if x.startswith(prefix)]
        need(found==[want],"exact ad-hoc code signature identity")
    need(type(entitlements) is bytes and len(entitlements)<=32768,"bounded entitlement bytes")
    claims=plistlib.loads(entitlements,dict_type=UniqueDict) if entitlements else {}
    need(type(claims) in (dict,UniqueDict),"entitlement dictionary")
    allowed={GROUP,"get-task-allow","com.apple.security.get-task-allow"}
    need(set(claims)<=allowed and all(claims[k] is True for k in claims if k!=GROUP),"unknown or invalid signed entitlement")
    need(not {"get-task-allow","com.apple.security.get-task-allow"}<=set(claims),"ambiguous debug entitlement")
    if kind in ("app","share"):
        need(claims.get(GROUP)==["group.com.jin.duoreader"],"exact application group entitlement")
    else:need(GROUP not in claims,"unexpected runner/plugin application group")
    return dict(displaySHA256=sha(display),displayBase64=base64.b64encode(display).decode("ascii"),
                entitlementsSHA256=sha(entitlements),entitlementsBase64=base64.b64encode(entitlements).decode("ascii"),claims=claims)
