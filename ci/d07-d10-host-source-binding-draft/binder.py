#!/usr/bin/env python3
"""Dormant exact host-source binding. No compile/run App, network, user files or writes."""
import argparse,base64,hashlib,json,re,types
from pathlib import Path
C="DuoReader/CollectionStore.swift"
R="DuoReader/ArchiveRecoveryPlan.swift"
H="DuoReader/ArchiveFileCheck.swift"
S="DuoReader/SourcePolicy.swift"
GATE="ci/d07-d10-selected40-integration-review/gate.py"
GATE_HASH="adf1c1853731d67930d33db8a612268b0a2bde2787941bb0285b8be6aeb00115"
SOURCE={
 C:"b6d69d32cd285a5495214d2c8a9b91e447305f2a2194e2d85d07853e4a94f1a6",
 R:"b8d303ffe703e917f9d58e131605a837054ea66ac86b884e83141af6969fc61f",
 H:"f075c02438678f92e8083c7354aace28452095b7a2ec723622a81a50548e4777",
 S:"cc0c16765d4cb26b264077590f8df2bc6615cbe1899c3704817061341ac620b2"}
HOST="63f0b0831475e24f578e084f1c994e2ab1a281dfc0064f2b69c168fed786ba1d"
MAIN="ci/archive-integrity-draft/main.swift"
EXTRA="ci/archive-transaction-draft/host_extra.swift"
EPUB="ci/epub-d09/build_fixture.py"
DOCX="ci/docx-sdk273/Harbor.b64"
FIXTURES={
 MAIN:"1691de7422bfb9e7dc462bd2ad4734f5ca4289ff5153f3e0fb19e5ce6dff5f25",
 EXTRA:"1aa7f23deaf0196c53c5c0aeadf1187fbdba9e41b72b6521dab866154445b2bd",
 EPUB:"dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567",
 DOCX:"e97fbf04918b4420a8cdf3ccd932e82f0eea7097b977dbdb9d47ae4809efb6fc"}
GENERATED={
 "Index.swift":"e8eca6da6ce6d9a97808f4662c0b0698661ce44be97ee691b8dea54aa3ed2576",
 "CatalogLanguage.swift":"c9d0843d5018ef78156339563c28dfb32cd5310b16428f118d057f0de19ad3a6",
 "main.swift":"4cafcac4cbd9b9b693298938a0a7b5ce596e7c963d17e33354b5cafc5f3ea49d",
 "ArchiveFileCheck.swift":SOURCE[H],
 "ArchiveRecoveryPlan.swift":SOURCE[R],
 "ArchivePlanChecks.swift":HOST,
 "Harbor.txt":"6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17",
 "PocketOrbit.epub":"c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a",
 "Harbor.docx":"8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"}
# Distinct compilation units. Never include generated main.swift in @main
# ArchivePlanChecks compile, never include full CollectionStore/SourcePolicy.
UNITS={
 "helper":["ArchiveFileCheck.swift","main.swift"],
 "plan":["Index.swift","CatalogLanguage.swift","ArchiveFileCheck.swift","ArchiveRecoveryPlan.swift","ArchivePlanChecks.swift"]}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,why):
    if not ok:raise ValueError(why)
def render(source,host,fixtures):
    need({p:sha(b) for p,b in source.items()}==SOURCE,"exact four predecessor/successor source rows")
    need(sha(host)==HOST,"exact group-plus-legacy host")
    need({p:sha(b) for p,b in fixtures.items()}==FIXTURES,"exact four prior fixture inputs")
    marker=b"@MainActor\nfinal class CollectionStore:"
    store=source[C]
    need(store.count(marker)==1 and len(re.findall(br"^@MainActor$",store,flags=re.M))==1,"exact actual model boundary")
    index,sep,suffix=store.partition(marker)
    need(index+sep+suffix==store and all(x in index for x in (
         b"struct BookSource:",b"struct StackGroup:",b"struct OwnedVolume:",b"struct RemovedVolume:",b"struct CollectionIndex:")),"lossless full model excerpt")
    need(all(x not in index for x in (b"class CollectionStore",b"func download(",b"func fetch(",b"func drain(",b"URLSession",b"UserDefaults")),"no app/network/store code in excerpt")
    # The enum itself is byte-for-byte extracted. No arbitrary edits to
    # SourcePolicy or permission behavior permitted in this host test.
    policy=source[S]
    pattern=br"^enum CatalogLanguage:[^\n]*\n(?:[^\n]*\n)*?^\}\n"
    matches=list(re.finditer(pattern,policy,flags=re.M))
    need(len(matches)==1,"unique CatalogLanguage enum")
    match=matches[0];enum=match.group(0)
    need(policy[:match.start()]+enum+policy[match.end():]==policy,"lossless enum extraction")
    old=fixtures[MAIN];needle=b"try ArchiveFileCheck.verify("
    need(old.count(needle)==9 and b"_ = "+needle not in old,"exact previous discard adaptation")
    adjusted=old.replace(needle,b"_ = "+needle)
    need(adjusted.replace(b"_ = "+needle,needle)==old,"discard inverse")
    helper=adjusted+fixtures[EXTRA]
    need(helper[:len(adjusted)]==adjusted and helper[len(adjusted):]==fixtures[EXTRA],"exact helper fixture concatenation")
    need(b"@main" not in helper and host.count(b"@main")==1,"separate Swift entry points")
    need(all(x in source[H] for x in (b"struct Proof:",b"func verify(",b"func verifyIncoming(",b"func stillMatches(",b"func stillMatchesIncoming(",b"func refillMissing(")),"helper symbol inventory")
    need(all(x not in host+helper for x in (b"jacketURL",b"cachesDirectory",b"UserDefaults",b"CollectionStore(",b"URLSession",b"FileManager.default.homeDirectoryForCurrentUser")),"no fixture protected path accessor or provider")
    # Exact public synthetic donor generator executed in memory, never main()
    # and never file access/network for the donor bytes.
    fixture=types.ModuleType("d07_d10_public_synthetic_epub")
    exec(compile(fixtures[EPUB],EPUB,"exec"),fixture.__dict__)
    txt="落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
    epub=fixture.build()
    docx=base64.b64decode(b"".join(fixtures[DOCX].split()),validate=True)
    out={"Index.swift":index,"CatalogLanguage.swift":enum,"main.swift":helper,
         "ArchiveFileCheck.swift":source[H],"ArchiveRecoveryPlan.swift":source[R],
         "ArchivePlanChecks.swift":host,"Harbor.txt":txt,"PocketOrbit.epub":epub,"Harbor.docx":docx}
    need({p:sha(b) for p,b in out.items()}==GENERATED,"exact generated source and donor bytes")
    need(set(out)==set(UNITS["helper"]+UNITS["plan"]+["Harbor.txt","PocketOrbit.epub","Harbor.docx"]),"exact two compilation units plus synthetic donors")
    return out
def main(repo,ref):
    # The predecessor's read-only gate already binds product path inventory,
    # map hashes and old/new inverses. Reuse, don't change its source.
    import subprocess
    def git(*a):return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
    need(re.fullmatch(r"[0-9a-f]{40}",ref) and git("rev-parse","HEAD").decode().strip()==ref,"exact HEAD")
    raw=git("show",ref+":"+GATE)
    need(sha(raw)==GATE_HASH,"exact predecessor map gate")
    g=types.ModuleType("bound_gate");exec(compile(raw,GATE,"exec"),g.__dict__)
    formal=g.load_formal(repo,ref)
    need(g.mapsha(formal)==g.FORMAL,"formal product drift")
    raw=git("show",ref+":"+g.BASE)
    need(sha(raw)==g.BASE_SHA,"exact predecessor loader")
    m=types.ModuleType("source_predecessor");exec(compile(raw,g.BASE,"exec"),m.__dict__)
    _,_,source,maps=m.derive(repo,ref)
    need({p:g.sha(source[p]) for p in g.SUPPORT}==g.SUPPORT,"predecessor actual support bytes")
    inputs={p:git("show",ref+":"+p) for p in g.PINS}
    successor,changed,host=g.advance(maps,{p:source[p] for p in g.OLD},inputs,formal)
    need({k:g.mapsha(v) for k,v in successor.items()}=={k:v[2] for k,v in g.MAPS.items()},"exact bound successor maps")
    source={**source,**changed}
    out=render({p:source[p] for p in SOURCE},host,{p:git("show",ref+":"+p) for p in FIXTURES})
    print(json.dumps({"sourceOnly":True,"actualSwift":False,"actualApp":False,
          "units":UNITS,"inputs":{p:{"bytes":len(b),"sha256":sha(b)} for p,b in out.items()}},sort_keys=True))
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--repo",type=Path,required=True);ap.add_argument("--ref",required=True)
    a=ap.parse_args();main(a.repo.resolve(strict=True),a.ref)
