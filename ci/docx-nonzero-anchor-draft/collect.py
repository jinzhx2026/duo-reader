"""Read-only DOCX nonzero-anchor evidence contract; not a native receipt finalizer."""
from pathlib import Path
import sys, re, math, plistlib, json
sys.path.insert(0,str(Path.cwd()/"ci/d09"))
import d09
import fixture as f
TITLE="HarborAnchor"
CASE="DuoReaderUITests/DOCXRootTests/testExportDOCXAndReopen"
HEADINGS={"0":1,"2":2}
def need(ok,why):d09.require(ok,why)
def proof_bytes():
    raw=f.build(f.original())
    need(len(raw)==834603 and f.sha(raw)==f.DIGEST,"generated fixture drift")
    return raw
def parser_report(path,expected):
    row=d09.read_json(path,256<<10)
    need(isinstance(row,dict) and set(row)=={"version","name","bytes","sha256","direct","snapshot","stage"},"parser schema")
    need(row["version"]=="DOCX-ANCHOR-PARSER-1" and row["name"]==f.NAME and type(row["bytes"]) is int
         and row["bytes"]==len(expected) and row["sha256"]==f.DIGEST,"parser input identity")
    for key in ("direct","snapshot"):
        value=row[key]
        need(isinstance(value,dict) and set(value)=={"rows","headings"} and value["rows"]==list(f.EXPECTED),"exact native parser rows")
        h=value["headings"]
        need(isinstance(h,dict) and h==HEADINGS and all(type(n) is int for n in h.values()),"exact native headings")
    stage=row["stage"]
    need(isinstance(stage,dict) and set(stage)=={"extension","bytes","sha256","originalUnchanged"} and
         stage["extension"]=="docx" and type(stage["bytes"]) is int and stage["bytes"]==len(expected) and
         stage["sha256"]==f.DIGEST and stage["originalUnchanged"] is True,"native staging bytes")

def ui_anchor(path):
    log=d09.evidence_file(path,8<<20).decode("utf-8",errors="strict")
    rows=[]
    for line in log.splitlines():
        m=re.fullmatch(r"D09 ([A-Za-z0-9-]+) ([0-9]+(?:\.[0-9]+)?)",line)
        if m:
            t=float(m[2]);need(math.isfinite(t),"invalid UI time")
            rows.append((m[1],t))
    # Exact stage multiplicity, preserving actual system picker optional
    # browse/confirm routes rather than assuming a confirm button always.
    names=[n for n,_ in rows]
    target=[n for n in names if n.startswith("docx-anchor-target-")]
    reopened=[n for n in names if n.startswith("docx-anchor-reopened-")]
    need(len(target)==len(reopened)==1,"unique dynamic anchor marks")
    a=re.fullmatch(r"docx-anchor-target-(1[0-9]|2[0-5])",target[0])
    b=re.fullmatch(r"docx-anchor-reopened-(1[0-9]|2[0-5])",reopened[0])
    need(a and b and a[1]==b[1],"actual nonzero UI anchor mismatch")
    order=("export","save-root","save","enter","inventory","local","inventory-dismissed",
           "reader-root","reader-select","reader-returned","inventory-restored","read",target[0],
           "docx-tools","docx-close","docx-reopen-inventory","docx-reopen",reopened[0])
    # Existing test taps local once via tap(); no additional marks on waits.
    need(all(names.count(n)==1 for n in order),"missing or duplicate real UI stage")
    positions=[names.index(n) for n in order]
    need(positions==sorted(positions) and all(rows[i][1]<=rows[j][1] for i,j in zip(positions,positions[1:])),"actual UI stage order/time")
    if "reader-confirm" in names:
        need(names.count("reader-confirm")==1 and names.index("reader-select")<names.index("reader-confirm")<names.index("reader-returned"),"picker confirm order")
    return int(a[1])

def verify(data,proof,report):
    data=Path(data);proof=Path(proof);expected=proof_bytes()
    parser_report(Path(report),expected)
    summary=d09.read_json(proof/"summary.json")
    need(summary.get("result")=="Passed" and all(type(summary.get(k,0)) is int and summary.get(k,0)==v
         for k,v in dict(totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0).items())
         and "failedTests" in summary,"real single XCTest outcome")
    phone=d09.read_json(proof/"phone.json")
    need(all(phone.get(k)==v for k,v in dict(case=CASE,runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",
      ios="27.3",model="iPhone18,3",kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",state="Booted").items()),"native case/device mismatch")
    marker=data/"tmp";root=data/"Library/Application Support/Collection"
    file=root/(f.DIGEST+".docx")
    need(d09.evidence_file(file,len(expected))==expected,"actual imported original bytes")
    catalog=d09.read_json(root/"index.json")
    rows=catalog.get("volumes")
    need(isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict) and catalog.get("removed") in (None,[]),"fresh unique catalog")
    need(all(rows[0].get(k)==v for k,v in dict(id=f.DIGEST,title=TITLE,file=file.name,source=None).items()),"actual catalog identity")
    need(d09.evidence_file(marker/"d09-selected",64)==b"single-match","actual selection callback")
    for name in ("handoff","created","dismissed"):
        need(d09.evidence_file(marker/("d09-"+name),1)==b"\x01","actual lifecycle "+name)
    need(d09.absent(marker/"d09-cancelled"),"actual cancellation")
    target=ui_anchor(proof/"run.log")
    for name in ("close","restored"):
        need(d09.evidence_file(marker/("d09-docx-"+name+"-anchor"),1)==bytes([target]),"actual measured "+name+" anchor")
    prefs=plistlib.loads(d09.evidence_file(data/"Library/Preferences/com.jin.duoreader.plist",4<<20))
    saved=prefs.get("owned."+f.DIGEST+".paragraph")
    need(type(saved) is int and saved==target,"persisted exact nonzero anchor")
    return {"callback":True,"byte_match":True,"catalog":True,
        "lifecycle":{"handoff":True,"created":True,"cancelled":False,"dismissed":True,"selected":True},
        "parser_exact":True,"actual_anchor":target,"persisted_reading":True,"observed_restored_anchor":True}
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",required=True,type=Path);p.add_argument("--proof",required=True,type=Path)
    p.add_argument("--parser-report",required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.data,a.proof,a.parser_report),sort_keys=True))
