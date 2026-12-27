"""Inert source transform review: verifies formal blobs, never writes App files."""
import argparse, difflib, hashlib, itertools, re, subprocess, sys, unicodedata
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
ATLAS="DuoReader/StarAtlas.swift"

def once(text, old, new):
    assert text.count(old)==1, old
    return text.replace(old,new,1)

def transform(src):
    out=once(src,"import SwiftUI\n","import SwiftUI\nimport CryptoKit\nimport Foundation\n")
    out=once(out,"                            actions(hit, quote, subject: topic.name)\n","                            actions(hit, quote, subject: topic.name, paired: true)\n")
    computed=r'''
    @ViewBuilder private func pairedActionLabel<V: View>(
        _ action: V, enabled: Bool, passage: KnowledgeMap.Passage, verb: String
    ) -> some View {
        if enabled {
            let unit = passage.address.book.hasPrefix("owned.") ? "段" : "页"
            action.accessibilityLabel("\(verb)，《\(passage.book)》，第 \(passage.address.page + 1) \(unit)")
        } else {
            action
        }
    }

    private func pairedActionID(_ address: PageAddress, verb: String) -> String {
        let key = address.book.precomposedStringWithCanonicalMapping
        let digest = SHA256.hash(data: Data(("atlas-pair-edition-v1\0" + key).utf8))
            .map { String(format: "%02x", $0) }.joined()
        return "atlas-pair-\(verb)-v1-\(digest)-p\(address.page + 1)"
    }

    private func actions(_ hit: KnowledgeMap.Passage, _ quote: String, subject: String? = nil,
                         paired: Bool = false) -> some View {
        let scoped = paired && evidence == nil
        let noteVerb = hit.note.isEmpty ? "写笔记" : "编辑笔记"
        return HStack {'''
    out=once(out,"    private func actions(_ hit: KnowledgeMap.Passage, _ quote: String, subject: String? = nil) -> some View {\n        HStack {",computed.lstrip("\n"))
    out=once(out,"            if evidence == nil {\n                Button {\n                    let term = subject",
             "            if evidence == nil {\n                let noteAction = Button {\n                    let term = subject")
    out=once(out,r'                .accessibilityIdentifier("write-\(hit.address.page + 1)")',r'''                pairedActionLabel(noteAction, enabled: scoped, passage: hit, verb: noteVerb)
                    .accessibilityIdentifier(scoped ? pairedActionID(hit.address, verb: "write") : "write-\(hit.address.page + 1)")''')
    out=once(out,"            Button { open(ReadingDestination(address: hit.address, quote: quote)) } label: {",
             "            let openAction = Button { open(ReadingDestination(address: hit.address, quote: quote)) } label: {")
    out=once(out,r'            .accessibilityIdentifier(evidence.map { "citation-\($0.entries[hit.address.page].location.offset)" } ?? "source-\(hit.address.page + 1)")',r'''            pairedActionLabel(openAction, enabled: scoped, passage: hit, verb: "回到原文")
                .accessibilityIdentifier(evidence.map { "citation-\($0.entries[hit.address.page].location.offset)" }
                    ?? (scoped ? pairedActionID(hit.address, verb: "open") : "source-\(hit.address.page + 1)"))''')
    return out

def model(records):
    out={}
    for key,title,page,quote,note in records:
        raw="atlas-pair-edition-v1\0"+unicodedata.normalize("NFC",key)
        token=hashlib.sha256(raw.encode()).hexdigest()
        for verb,label in (("open","回到原文"),("write","编辑笔记" if note else "写笔记")):
            ident=f"atlas-pair-{verb}-v1-{token}-p{page+1}"
            assert ident not in out and key not in ident
            unit="段" if key.startswith("owned.") else "页"
            out[ident]=(f"{label}，《{title}》，第 {page+1} {unit}",(key,page,quote))
    return out

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("repo")
    cli.add_argument("--preview",action="store_true",help="print proposed diff only; never apply")
    args=cli.parse_args()
    read=lambda p:subprocess.check_output(["git","-C",args.repo,"show",BASE+":"+p],text=True)
    source=read(ATLAS)
    source_hash=hashlib.sha256(source.encode()).hexdigest()
    assert source_hash==SOURCE_SHA
    candidate=transform(source)
    assert 'ForEach([first, second], id: \\.self)' in candidate
    assert candidate.count("paired: true")==1
    assert candidate.count("ReadingDestination(address: hit.address, quote: quote)")==source.count("ReadingDestination(address: hit.address, quote: quote)")==1
    exact_note=r"""editing = Draft(hit: hit, sentence: hit.note.isEmpty ? quote : hit.original,
                                    subject: hit.annotation?.subject ?? term)"""
    assert exact_note in source and exact_note in candidate
    assert r'citation-\($0.entries[hit.address.page].location.offset)' in candidate
    assert r'"write-\(hit.address.page + 1)"' in candidate and r'"source-\(hit.address.page + 1)"' in candidate
    assert "paired && evidence == nil" in candidate
    assert candidate.count("actions(hit, quote, subject: topic.name)")==1
    assert 'var id: String { "\\(book)#\\(page)" }' in read("DuoReader/KnowledgeMap.swift")
    atlas=read("DuoReaderUITests/AtlasTests.swift")
    assert '"source-1"' in atlas and r'dropFirst("write-".count)' in atlas and r'"source-\(page)"' in atlas
    assert '"source-1"' in read("ci/TopicReturnTests.swift")
    assert '"citation-213"' in read("DuoReaderUITests/ReadingModeVideoTests.swift")
    app=read("DuoReader/DuoReaderApp.swift"); corpus=read("DuoReader/LibraryTexts.swift")
    records=[]
    for name in ("harbor","night"):
        key,title=re.search(r'Book\(storageKey: "([^"]+)", title: "([^"]+)".*text: \.'+name+r'\)',app).groups()
        raw=re.search(r'static let '+name+r' = LibraryText\(.*?pages: \[\s*"([^"]+)"',corpus,re.S)[1]
        # Match the first complete Lighthouse sentence in the first-page body.
        quote=next(line for line in raw.split(r"\n\n")[1].split("。") if "灯塔" in line)+"。"
        records.append((key,title,0,quote,name=="night"))
    assert records[0][3]!=records[1][3]
    distinct=model(records)
    assert len(distinct)==4 and len({v[0] for v in distinct.values()})==4
    assert all(model(p)==distinct for p in itertools.permutations(records))
    assert {x[1] for x in distinct.values()}=={(x[0],x[2],x[3]) for x in records}
    duplicates=model([(key,"同名",page,quote,False) for key,title,page,quote,note in records])
    assert len(duplicates)==4 and len({v[0] for v in duplicates.values()})==2
    if args.preview:
        sys.stdout.writelines(difflib.unified_diff(source.splitlines(True),candidate.splitlines(True),ATLAS,ATLAS+" (preview only)"))
    else:
        print("PASS: formal sources, Lighthouse fixture, stable IDs in both orders, full destination, original selectors, duplicate-title caveat")

SOURCE_SHA="692f39746d0020579e37537b833c1c35ea4478bb5d2cd36cc0acb68368393d13"
if __name__=="__main__": main()
