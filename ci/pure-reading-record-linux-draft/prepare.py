#!/usr/bin/env python3
"""Stage only exact public Foundation source fixture inputs. No fetch/build/workflow."""
import argparse,hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
M=json.loads((HERE/"manifest.json").read_bytes())
def require(ok,msg):
    if not ok: raise ValueError(msg)
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def replay(s,spec):
    require(blob(s.encode())==spec["input_sha"],"input pin "+spec["path"])
    before=s
    for e in spec["edits"]:
        require(e["before"] and s.count(e["before"])==1,"ambiguous source anchor")
        s=s.replace(e["before"],e["after"],1)
    require(blob(s.encode())==spec["output_sha"],"output pin "+spec["path"])
    back=s
    for e in reversed(spec["edits"]):
        require(e["after"] and back.count(e["after"])==1,"ambiguous inverse")
        back=back.replace(e["after"],e["before"],1)
    require(back==before,"inverse mismatch")
    return s
def assemble(root,owner):
    stock={}
    for p,h in M["context_pins"].items():
        data=(root/p).read_bytes()
        require(blob(data)==h,"source pin "+p)
        stock[p]=data.decode("utf-8","strict")
    owner_bytes=owner.read_bytes()
    ref=M["owner_reference"]
    require(blob(owner_bytes)==ref["blob"],"owner public workflow pin")
    owner_src=owner_bytes.decode("utf-8","strict")
    for term in (ref["image"],"--network=none","--read-only","--cap-drop=ALL","--pull=never","Swift version 6\\.4\\.3","30 strict PDF lexical fixtures passed"):
        require(term in owner_src,"public lane mismatch "+term)
    def rec(p): return json.loads(stock[M["replay"][p]])
    p=rec("pdf")["helper"]
    strict=next(f for f in rec("strict")["files"] if f["path"]==p["path"])
    recspec=next(f for f in rec("record")["files"] if f["path"]=="DuoReader/ReadingRecord.swift")
    helper=replay(replay(stock[p["path"]],p),strict)
    record=replay(stock[recspec["path"]],recspec)
    prefix="ci/e01-record-json-admission-draft/"
    outputs={
        "ReadingWindow.swift":stock["DuoReader/ReadingWindow.swift"],
        "ReaderLayout.swift":stock["DuoReader/ReaderLayout.swift"],
        "ReadingRecord.swift":record,
        "StrictReadingRecordJSON.swift":helper,
        "StrictReadingRecordJSONFixtures.swift":stock[prefix+"StrictReadingRecordJSONFixtures.swift"],
        "fixtures.json":stock[prefix+"fixtures.json"],
    }
    require(set(outputs)==set(M["outputs"]),"file inventory")
    for path,text in outputs.items():
        require(blob(text.encode())==M["outputs"][path],"final output pin "+path)
        if path.endswith(".swift"):
            require(not any(line.startswith(("import SwiftUI","import UIKit","import PDFKit","import CoreText","import NaturalLanguage")) for line in text.splitlines()),"unexpected framework dependency")
    rows=json.loads(outputs["fixtures.json"])
    require(len(rows)==56 and len({row["name"] for row in rows})==56 and sum(row["expected"]=="accept" for row in rows)==9,"exact fixture inventory")
    require("StrictReadingRecordJSON.readingRecord(from:" in outputs["StrictReadingRecordJSONFixtures.swift"],"actual pure admission")
    require("pdfAnchorFields(from:" not in outputs["StrictReadingRecordJSONFixtures.swift"],"no PDF repeat")
    return outputs
def stage(root,owner,out):
    root=root.resolve();out=out.resolve()
    require(not out.is_relative_to(root),"output must be external to frozen inputs")
    require(not out.exists(),"fresh output required")
    outputs=assemble(root,owner)
    out.mkdir(mode=0o700)
    for p,s in outputs.items():
        with (out/p).open("xb") as f: f.write(s.encode("utf-8"))
    require(set(p.name for p in out.iterdir())==set(outputs),"staged inventory")
    for p,h in M["outputs"].items():
        require(blob((out/p).read_bytes())==h,"staged bytes "+p)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=pathlib.Path)
    parser.add_argument("owner_workflow",type=pathlib.Path)
    parser.add_argument("out",type=pathlib.Path)
    args=parser.parse_args()
    stage(args.root,args.owner_workflow,args.out)
    print("Prepared 5 exact Swift sources + 1 exact JSON fixture, 56 + 1 cases unexecuted; no Swift build.")
if __name__=="__main__":
    main()
