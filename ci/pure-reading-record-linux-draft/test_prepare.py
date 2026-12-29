#!/usr/bin/env python3
"""Actual isolated preparation and fail-closed tests; no Swift execution."""
import pathlib,sys,tempfile,runpy
here=pathlib.Path(__file__).resolve().parent
ns=runpy.run_path(str(here/"prepare.py"))
root=pathlib.Path(sys.argv[1]);owner=pathlib.Path(sys.argv[2])
M=ns["M"];stage=ns["stage"];blob=ns["blob"]
with tempfile.TemporaryDirectory() as name:
    temp=pathlib.Path(name)
    out=temp/"positive"
    stage(root,owner,out)
    assert set(p.name for p in out.iterdir())==set(M["outputs"])
    assert all(blob((out/p).read_bytes())==h for p,h in M["outputs"].items())
    mirror=temp/"input"
    for p,h in M["context_pins"].items():
        q=mirror/p;q.parent.mkdir(parents=True,exist_ok=True)
        q.write_bytes((root/p).read_bytes())
    def refuse(inp,ref,output):
        try: stage(inp,ref,output)
        except (ValueError,FileNotFoundError): return
        raise AssertionError("unexpected preparation")
    count=0
    for p in ("DuoReader/ReadingRecord.swift","ci/e01-strict-atlas-read-draft/recipe.json","ci/e01-record-json-admission-draft/fixtures.json"):
        q=mirror/p;data=q.read_bytes();q.write_bytes(data+b"\n")
        bad=temp/("bad"+str(count));refuse(mirror,owner,bad);assert not bad.exists()
        q.write_bytes(data);count+=1
    changed=temp/"wrong-owner";changed.write_bytes(owner.read_bytes()+b"\n")
    bad=temp/"bad-owner";refuse(root,changed,bad);assert not bad.exists();count+=1
    bad=mirror/"inside-output";refuse(mirror,owner,bad);assert not bad.exists();count+=1
    refuse(root,owner,out);assert all(blob((out/p).read_bytes())==h for p,h in M["outputs"].items());count+=1
    print(f"1 actual exact source preparation + {count} refusal controls passed; no Swift execution.")
