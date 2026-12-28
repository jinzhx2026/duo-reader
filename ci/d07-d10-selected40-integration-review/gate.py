#!/usr/bin/env python3
"""Source-only successor map gate. No compile, App, workflow, user file or write."""
import argparse, hashlib, json, re, subprocess, types
from pathlib import Path
C="DuoReader/CollectionStore.swift"
R="DuoReader/ArchiveRecoveryPlan.swift"
H="DuoReader/ArchiveFileCheck.swift"
S="DuoReader/SourcePolicy.swift"
G="DuoReader/GroupEditor.swift"
L="DuoReader/ReadingLamp.swift"
HOST="ci/archive-transaction-followup-draft/ArchivePlanChecks.swift"
D07="ci/d07-fetch-exclusive-inner-temp-draft/"
D10="ci/d10-group-identity-draft/"
LEGACY="ci/d10-group-legacy-wire-host-draft/LEGACY_WIRE_HOST.review.diff"
BASE="ci/d07-selected40-composition-draft/verify.py"
BASE_SHA="8286eae23c866fa5e2171eb18a6c0c04dcd90c4f3cb8fd4b569720b38d0987c7"
FORMAL="e1033d9247464beb563f9445f53ea76b9d98f527c5d08039f7cce8410433c1d4"
OLD={C:"44f935ea42dae7f4076f14d0bed0731ee40c9a457a7d1ef4e33a71ec1603f63d",
     R:"e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f"}
NEW={C:"b6d69d32cd285a5495214d2c8a9b91e447305f2a2194e2d85d07853e4a94f1a6",
     R:"b8d303ffe703e917f9d58e131605a837054ea66ac86b884e83141af6969fc61f"}
SUPPORT={H:"f075c02438678f92e8083c7354aace28452095b7a2ec723622a81a50548e4777",
         S:"cc0c16765d4cb26b264077590f8df2bc6615cbe1899c3704817061341ac620b2",
         G:"e2d7f3d432bae2c884aa520f91976dcefa7401cf42fe6e082557233073298a37",
         L:"d23ee8a9a0c5a6ae8581b80b2952432dcd0cd0d2b04e474c3798e0daf4bcf6e6"}
MAPS={"focusMap":(40,"bd2f18c3ca60f4d80231f68e6a52985ece90c0ab2ae50070873821f07f292a8d","bad2f49baf77743c0930d3a318c2bd4090fec8e2c10609e622ecdb94b684d044"),
      "fullMap":(133,"228664624b52208484fdd8ce29e903569a2f4d07966cc2d3406e22e789b3f906","123cc308f45349f4ed3acb4c151ac9a806226c5e07383843837ceb43c9ae9a93")}
PINS={
 D07+"old1.swift.txt":"992274e3b00ddb4a91876132dab032022a7ed961528c9f9aad8f7ef11ae583af",
 D07+"new1.swift.txt":"c5a5fb5b2433399688cdcac07240991658be7845f83d05c759b00eb33691e538",
 D07+"old2.swift.txt":"ec06d50be021ca67396f1f04ffa5b8f5bb28003faee8484db6ecbf03320f8958",
 D07+"new2.swift.txt":"2369fced3e0cde9ce616b60048231303fd8f4f128c552cf0228156850de9eb49",
 D10+"GROUP_IDENTITY.review.diff":"3961d656e06541fd553387165993bf369a571f705399611f41533c2d3099b3f9",
 D10+"HOST_CHECKS.review.diff":"5cc129b9913bf2961d293648ecfdd6a3a0e9dac722bad0624775a0db5e1116ec",
 LEGACY:"890cfe4dcd7f2242665ef84a212b810e6a53613f460c43a9562100628b1976d9",
 HOST:"b8559975e50aaeef4b77e4c3669cfb69560032f6331f06ab968bdfd0582ea557"}
HOST_MID="14acdd0c1f1bb71fa1ec30310370af87f501f80b4792aaeef7b43b483682d449"
HOST_POST="63f0b0831475e24f578e084f1c994e2ab1a281dfc0064f2b69c168fed786ba1d"
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def need(ok,why):
    if not ok:raise ValueError(why)
def apply(raw,pairs,reverse=False):
    for a,b in (reversed(pairs) if reverse else pairs):
        if reverse:a,b=b,a
        need(bool(a) and bool(b) and raw.count(a)==1,"exact unique hunk")
        raw=raw.replace(a,b,1)
    return raw
def diff(raw,name):
    head=b"--- a/"+name+b"\n+++ b/"+name+b"\n"
    need(raw.startswith(head) and raw.count(b"\n--- a/")==0,"one exact diff path")
    pairs=[]
    for h in re.split(br"^@@ [^\n]+\n",raw,flags=re.M)[1:]:
        lines=h.splitlines(True)
        need(all(x[:1] in (b" ",b"-",b"+") for x in lines),"diff line schema")
        pairs.append((b"".join(x[1:] for x in lines if x[:1] in (b" ",b"-")),
                      b"".join(x[1:] for x in lines if x[:1] in (b" ",b"+"))))
    need(bool(pairs),"diff hunks")
    return pairs
def apply_checked(raw,pairs,pre,post):
    need(sha(raw)==pre,"source preimage")
    out=apply(raw,pairs)
    need(sha(out)==post and apply(out,pairs,True)==raw,"source postimage/inverse")
    return out
def advance(maps,src,inputs,formal):
    # Only changed paths are reconstructed here. Unchanged rows remain bound
    # to the predecessor's validated maps, not claimed freshly compiled.
    need(len(formal)==122 and mapsha(formal)==FORMAL,"formal product blob/mode baseline drift")
    need(set(src)==set(OLD) and set(inputs)==set(PINS),"exact input inventory")
    need({p:sha(v) for p,v in inputs.items()}==PINS,"exact input blob digests")
    c_pairs=[(inputs[D07+f"old{i}.swift.txt"],inputs[D07+f"new{i}.swift.txt"]) for i in (1,2)]
    r_pairs=diff(inputs[D10+"GROUP_IDENTITY.review.diff"],b"ArchiveRecoveryPlan.swift")
    c=apply_checked(src[C],c_pairs,OLD[C],NEW[C])
    r=apply_checked(src[R],r_pairs,OLD[R],NEW[R])
    # Host-only fixture follows exactly group-host then legacy-wire; never add
    # this harness to App/XCTest source map.
    first=diff(inputs[D10+"HOST_CHECKS.review.diff"],b"ArchivePlanChecks.swift")
    second=diff(inputs[LEGACY],b"ArchivePlanChecks.swift")
    host=apply_checked(inputs[HOST],first,PINS[HOST],HOST_MID)
    host=apply_checked(host,second,HOST_MID,HOST_POST)
    proposed={}
    need(set(maps)==set(MAPS),"exact map inventory")
    for k,(count,pre,post) in MAPS.items():
        before=maps[k]
        need(len(before)==count and mapsha(before)==pre,"predecessor map")
        need(all(before.get(p)==v for p,v in {**OLD,**SUPPORT}.items()),"changed/support row pins")
        after={**before,**NEW}
        need(set(after)==set(before) and {p for p in before if before[p]!=after[p]}==set(NEW),"two-path scope")
        need(mapsha(after)==post and {**after,**OLD}==before,"successor map/inverse")
        need(HOST not in after and all(not p.endswith("ArchivePlanChecks.swift") for p in after),"host fixture excluded")
        proposed[k]=after
    need(all(proposed["fullMap"].get(p)==v for p,v in proposed["focusMap"].items()),"map containment")
    need(set(formal)<=set(proposed["fullMap"]),"no formal source omitted")
    return proposed,{C:c,R:r},host
def git(repo,*args):
    return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=120)
def load_formal(repo,ref):
    out={}
    raw=git(repo,"ls-tree","-r","-z","--full-tree",ref,"--","Config","DuoReader","DuoReaderUITests","Share","project.yml")
    for row in raw.split(b"\0"):
        if not row:continue
        meta,path=row.split(b"\t",1);mode,kind,obj=meta.split()
        need(kind==b"blob","formal nonblob entry")
        name=path.decode("utf-8")
        need(name not in out,"duplicate formal path")
        out[name]=[mode.decode(),obj.decode()]
    return out
def main(repo,ref):
    need(re.fullmatch(r"[0-9a-f]{40}",ref) and git(repo,"rev-parse","HEAD").decode().strip()==ref,"exact HEAD")
    formal=load_formal(repo,ref)
    need(mapsha(formal)==FORMAL,"formal product drift")
    raw=git(repo,"show",ref+":"+BASE)
    need(sha(raw)==BASE_SHA,"exact predecessor loader")
    mod=types.ModuleType("d07_predecessor");exec(compile(raw,BASE,"exec"),mod.__dict__)
    _,_,source,maps=mod.derive(repo,ref)
    need({p:sha(source[p]) for p in SUPPORT}==SUPPORT,"predecessor actual support bytes")
    inputs={p:git(repo,"show",ref+":"+p) for p in PINS}
    proposed,_,_=advance(maps,{p:source[p] for p in OLD},inputs,formal)
    print(json.dumps({"sourceOnly":True,"actualSwift":False,"actualApp":False,"maps":{k:mapsha(v) for k,v in proposed.items()},"host":HOST_POST},sort_keys=True))
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--repo",type=Path,required=True);ap.add_argument("--ref",required=True);a=ap.parse_args()
    main(a.repo.resolve(strict=True),a.ref)
