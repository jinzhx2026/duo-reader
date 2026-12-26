"""Exact A06 V1 native route, additional original span and compiler scope admission."""
import argparse,contextlib,hashlib,importlib.util,io,json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
CI=Path(__file__).resolve().parents[1]
V1=CI/"a06-owned-cold-native-draft"
PINS={
 "a06-owned-cold-native-draft/native.py":"b1cc1ef734aad85faf5d85c2f56667a73719079dcbc96fc2cda8b7be216eb8f4",
 "a06-owned-cold-native-draft/source.py":"094ceb811d5030a6ec314759fb395e96054c5aec451126511013919676374da5",
 "a06-owned-cold-native-draft/manifest.json":"38ec05ec4bd1f45340d3b8631633eb93b22a77fe8c0b315ffce0b06d5dbcb58b",
 "a06-owned-cold-native-draft/OwnedReadingAppearanceColdTests.swift":"966f35890c70c2c0e5177de361b86840515fdb3c03f4b5d63d9857b54f95cff2",
 "strict-swift-filelist-draft/filelist.py":"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d",
 "d09_original_gate.py":"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
 "original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
 "d09/d09.py":"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
for path,h in PINS.items():
    p=CI/path;need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==h,"exact A06 prior input "+path)
sys.path.insert(0,str(V1))
import native as old
import source as src
import d09_original_gate as gate
d09=old.d09
M=json.loads((V1/"manifest.json").read_bytes(),object_pairs_hook=d09.unique_pairs)
CASE=old.CASE
MARKER="A06_REAL_FILES_COLD_APPEARANCE_V2_PASS"
CLIPS=("01-export","02-import")
MARKS=("save-root","save","enter","a06-home-desk","a06-home-reading","a06-home-paper","a06-home-brightness","a06-home-done","inventory-dismissed","reader-root","reader-select","reader-returned","inventory-restored","original-text","listen-enabled","a06-owned-desk","a06-owned-font-decrease","a06-owned-paper","a06-brightness-adjust","a06-brightness-82","a06-owned-done","a06-return-library","a06-reverse-desk","a06-reverse-reading","a06-reverse-done","a06-settings-roundtrip","a06-before-restart","a06-reader-terminated","a06-second-launch","a06-second-enter","a06-second-inventory","a06-second-read","a06-second-original-text","a06-second-tools","a06-second-desk","a06-second-done","a06-cold-settings-verified")
GROUPS=(MARKS[:2],MARKS[2:])
OUT=Path("citation-proof")
def parse(raw):return json.loads(raw,object_pairs_hook=d09.unique_pairs)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def one(lines,prefix):
    rows=[(i,x[len(prefix):]) for i,x in enumerate(lines) if x.startswith(prefix)]
    need(len(rows)==1,"missing/repeated "+prefix)
    return rows[0]
def report_shape(report):
    need(set(report)=={"DuoReader","DuoReaderUITests"},"compiler target identities")
    for target,count in (("DuoReader",31),("DuoReaderUITests",2)):
        row=report[target];v=row.get("matchingFileSHA256")
        need(set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count and isinstance(v,list) and v and v==sorted(set(v)) and all(isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) for x in v),"compiler filelist count/digest "+target)
def build_report(root,ref):
    # V1 exact reconstruction and complete source/plist/recorder audit untouched.
    # Its before/after marker remains exactly twice; this independent repeat
    # records only the new named report, not a third legacy plist marker.
    with contextlib.redirect_stdout(io.StringIO()):
        plists=src.verify_generated(root,ref)
    need(plists==parse(d09.evidence_file(root/OUT/"a06-generated.json",4096)),"native generated plist drift")
    products=root/"build/Build/Products/Debug-iphonesimulator"
    for p in (products/"DuoReader.app/DuoReader",products/"DuoReader.app/PlugIns/BookShare.appex/BookShare"):
        need(p.is_file() and p.stat().st_size>0,"missing native compiled product")
    need(any(p.is_file() and p.stat().st_size>0 for p in products.rglob("DuoReaderUITests.xctest/DuoReaderUITests")),"missing native test binary")
    spec=importlib.util.spec_from_file_location("a06_v2_filelist",CI/"strict-swift-filelist-draft/filelist.py")
    f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
    report=f.verify(root,M["final"],root/"build/Build/Intermediates.noindex")
    report_shape(report)
    return dict(plists=plists,filelists=report)
def report_built(root,ref,final=False):
    result=build_report(root,ref)
    if final:
        lines=d09.evidence_file(root/OUT/"run.log",old.LOG_LIMIT).decode("utf8","strict").splitlines()
        need(canonical(result)==canonical(parse(one(lines,"A06_V2_COMPILED ")[1])),"native source/compiler inputs changed")
    print("A06_V2_FINAL" if final else "A06_V2_COMPILED",canonical(result),flush=True)
def coverage(proof,log):
    lines=log.splitlines();marks={}
    wanted=set(MARKS)
    order=[]
    for line in lines:
        fields=line.split()
        if len(fields)>=2 and fields[0]=="D09" and fields[1] in wanted:
            need(len(fields)==3 and fields[1] not in marks,"invalid/repeated required UI timestamp")
            stamp=float(fields[2]);need(math.isfinite(stamp),"nonfinite required UI timestamp")
            marks[fields[1]]=stamp;order.append(fields[1])
    need(tuple(order)==MARKS,"required A06 timestamp markers")
    need(all(marks[a]<marks[b] for a,b in zip(MARKS,MARKS[1:])),"non-increasing A06 UI timestamps")
    events=[parse(x) for x in d09.evidence_file(proof/"clips.jsonl",128<<10).decode().splitlines()]
    decoded=gate.decoder_rows(d09.evidence_file(proof/"pts.txt",4<<20));result={}
    for name,group in zip(CLIPS,GROUPS):
        rows=[e for e in events if e["clip"]==name]
        need([e["phase"] for e in rows]==["request","ready","released","result","stop","original"],"exact original recording chronology")
        request,ready,stop=(float(rows[i]["epoch"]) for i in (0,1,4))
        end=float(rows[3]["runner"])
        need(all(math.isfinite(v) for v in (request,ready,stop,end)) and all(ready<=marks[k]<=end for k in group),"A06 required UI outside original recording")
        vals=decoded[name];first=vals[0];span=vals[-1]-first
        minimum=max(0.,max(marks[k] for k in group)-ready-2.);maximum=stop-request+2.
        need(-.01<=first<=1. and span>0 and minimum<=span<=maximum,"original duration incompatible with required A06 UI interval "+name)
        result[name]=dict(firstPTS=first,decodedSpan=span,minimumDuration=minimum,maximumDuration=maximum,toleranceSeconds=2.)
    return result
def binding(proof,run=None,commit=None):
    proof=Path(proof);old.OUT=d09.OUT=proof
    log=d09.evidence_file(proof/"run.log",old.LOG_LIMIT).decode("utf8","strict")
    # V1 source/actual route, exact PID/storage/appearance/cleanup checks, no weakening.
    old.validate_log(log,M["fixture_sha"])
    d09.CASE=CASE;d09.validate(hevc=True)
    lines=log.splitlines()
    created=re.findall(r"(?m)^A06_CREATED_UUID ([0-9A-Fa-f-]{36})$",log)
    need(len(created)==1 and created[0].lower()==d09.read_json(proof/"phone.json")["udid"].lower(),"exact created/recorded/cleaned device binding")
    built=one(lines,"A06_V2_COMPILED ");final=one(lines,"A06_V2_FINAL ")
    report=parse(built[1]);need(set(report)=={"plists","filelists"} and canonical(report)==canonical(parse(final[1])),"final build input binding")
    report_shape(report["filelists"])
    expected={}
    for path in ("Config/Reader.plist","Config/Share.plist"):
        hashes=re.findall(r"(?m)^GENERATED_PLIST "+re.escape(path)+r" ([0-9a-f]{64})$",log)
        need(len(hashes)==2 and hashes[0]==hashes[1],"legacy generated plist hashes")
        expected[path]=hashes[0]
    need(report["plists"]==expected,"exact generated plist binding")
    # Both original clip sets, tables, decoded timestamps, summary and optional
    # independently authenticated manifest all still checked by original gate.
    gate.CASES={CASE};original=gate.verify(proof,case=CASE,manifest_run=run,manifest_commit=commit)
    closed=one(lines,"A06_CLEANUP ")
    first=one(lines,"A06_CHECKPOINT first ");reopened=one(lines,"A06_CHECKPOINT reopened ")
    audit=one(lines,"A06_GENERATED_SCOPE audit-after")
    need(audit[0]<built[0]<first[0]<reopened[0]<closed[0]<final[0],"native build/reader/cold/cleanup/final chronology")
    span=coverage(proof,log)
    if run is not None:
        a=one(lines,"D09 ORIGINAL SAMPLE GATE OK ");b=one(lines,"A06 ORIGINAL SPAN PLAUSIBILITY OK ");marker=one(lines,MARKER)
        expected_original=dict(original,mode="pre-seal")
        need(final[0]<a[0]<b[0]<marker[0] and marker[1]=="" and canonical(parse(a[1]))==canonical(expected_original) and canonical(parse(b[1]))==canonical(span),"actual V2 terminal gate marker mismatch")
    return original,span
def validate(proof=OUT,run=None,commit=None):
    original,span=binding(proof,run,commit)
    print("D09 ORIGINAL SAMPLE GATE OK",json.dumps(original,sort_keys=True),flush=True)
    print("A06 ORIGINAL SPAN PLAUSIBILITY OK",canonical(span),flush=True)
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("built","final","validate","verify-receipt"));p.add_argument("--ref");p.add_argument("--proof",type=Path);p.add_argument("--run");p.add_argument("--commit");a=p.parse_args()
    if a.mode in ("built","final"):
        need(a.ref is not None and a.proof is None,"exact native source ref");report_built(Path.cwd(),a.ref,a.mode=="final")
    elif a.mode=="verify-receipt":
        need(a.proof is not None and a.run is not None and a.commit is not None,"authenticated extracted receipt identity");validate(a.proof,a.run,a.commit)
    else:
        need(a.proof is None and a.run is None and a.commit is None,"live preseal only");validate()
