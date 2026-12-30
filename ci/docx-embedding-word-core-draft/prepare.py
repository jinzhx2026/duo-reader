"""Dormant stock Word core + candidate: fixed synthetic donor and one stored XML alias."""
import argparse, base64, hashlib, io, json, subprocess, zipfile
from pathlib import Path
BASE="cced1c9c4f49d03d02eed122964544a70c40f998"
PINS={
"DuoReader/ImportedBook.swift":"e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d",
"ci/docx-embedding-path-case-draft/recipe.json":"4a7e82c471f9b02b02ffb3bf277bcee506382caa",
"ci/docx-sdk273/Harbor.b64":"4b557d92ac51e9cbb0da77b9a5b22d72c97171e2",
"ci/docx-unique-sentence-review-draft/fixture_review.py":"d2001ba26e991d10d5b8454d6c74da4d32a1eb99"}
ALIAS="WORD/EMBEDDINGS/note.xml"
CONTENT=b"<note>synthetic</note>"

def need(ok,label):
    if not ok: raise ValueError(label)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def blob(raw): return hashlib.sha1(("blob %d"%len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def info(name):
    p=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
    p.compress_type=zipfile.ZIP_STORED
    p.create_system=3
    p.external_attr=0o100644<<16
    return p
def make_alias(raw):
    stream=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as source, zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_STORED,allowZip64=False) as dest:
        names=source.namelist()
        need(source.testzip() is None and len(names)==len(set(x.lower() for x in names)) and ALIAS.lower() not in {x.lower() for x in names},"exact donor entries")
        for n in names: dest.writestr(info(n),source.read(n))
        dest.writestr(info(ALIAS),CONTENT)
    result=stream.getvalue()
    with zipfile.ZipFile(io.BytesIO(raw)) as source, zipfile.ZipFile(io.BytesIO(result)) as dest:
        need(dest.testzip() is None and dest.namelist()==source.namelist()+[ALIAS],"valid added entry")
        need(all(source.read(n)==dest.read(n) for n in source.namelist()) and dest.read(ALIAS)==CONTENT,"all original part bytes")
    return result

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("repo",type=Path);cli.add_argument("out",type=Path)
    a=cli.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not out.exists() and not out.is_relative_to(repo),"fresh private outside checkout")
    here=Path(__file__).resolve().parent
    def pinned(path):
        raw=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",BASE+":"+path],timeout=15)
        need(blob(raw)==PINS[path],"source pin")
        return raw
    stock=pinned("DuoReader/ImportedBook.swift")
    need(sha(stock)=="b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f","stock sha")
    r=json.loads(pinned("ci/docx-embedding-path-case-draft/recipe.json"))
    text=stock.decode("utf-8");candidate=text
    for e in r["edits"]:
        need(candidate.count(e["before"])==1,"exact edit");candidate=candidate.replace(e["before"],e["after"],1)
    need(blob(candidate.encode())=="00ad2bf3566046c54b86a22cb75d8705e6cc7fb3","candidate post")
    inverse=candidate
    for e in reversed(r["edits"]):
        need(inverse.count(e["after"])==1,"exact inverse");inverse=inverse.replace(e["after"],e["before"],1)
    need(inverse==text,"inverse")
    marker=b"// DOCX subset:"
    shape=stock[stock.index(b"struct ImportedBook:"):stock.index(b"    private static func extract(")]+b"}\n"
    def core(raw):
        need(raw.count(marker)==1,"core scope")
        return raw[raw.index(marker):]
    need(sha(core(stock))=="6f30f6b9edc683ac8c73a63c3193bb118c89a12b5f340bd15cd1fef8eeb588a4","prior actual core pin")
    builder=pinned("ci/docx-unique-sentence-review-draft/fixture_review.py")
    need(sha(builder)=="4491ec35c90418242bc5dda74363df3b3e324ec2b127b91d67765b04bbdc8d8d","builder sha")
    ns={"__name__":"pinned_synthetic_fixture"}
    exec(compile(builder,"<pinned-builder>","exec"),ns)
    base=base64.b64decode(b"".join(pinned("ci/docx-sdk273/Harbor.b64").split()),validate=True)
    donor=ns["build"](base)
    need(len(donor)==837195 and sha(donor)=="19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486","donor")
    alias=make_alias(donor)
    need(alias==make_alias(donor) and alias!=donor and len(alias)<8<<20,"deterministic alias")
    fixture=(here/"WordEmbeddingCoreFixtures.swift").read_bytes()
    out.mkdir(mode=0o700)
    prefix=b"import Foundation\nimport FoundationXML\n"
    for name,raw in [("stock.swift",stock),("candidate.swift",candidate.encode())]:
        assembled=prefix+shape+core(raw)+b"\n"+fixture
        need(b"import ZIPFoundation" not in assembled,"no external dependency")
        (out/name).write_bytes(assembled)
    (out/"original.docx").write_bytes(donor)
    (out/"alias.docx").write_bytes(alias)
    (out/"expected.json").write_text(json.dumps(ns["EXPECTED"],ensure_ascii=False),encoding="utf-8")
    (out/"module.modulemap").write_text('module CZlib [system] { header "/usr/include/zlib.h" link "z" export * }\n')
    print("DOCX WORD EMBEDDING SOURCE AND SYNTHETIC ZIP VERIFIED")
if __name__=="__main__": main()
