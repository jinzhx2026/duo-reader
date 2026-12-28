"""Dormant list-only selector successor to exact paired and note source previews."""
import hashlib,subprocess as sp,types,unicodedata
from pathlib import Path
AUDIT="bfe7d7cf56e55063f93ffa8c29438683ed9c0a45";TREE="4d8a9f52ef01c8436c00b26bcec00216e22bb5a6"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60";PATH="DuoReader/StarAtlas.swift"
PAIR="ci/atlas-paired-source-identity-draft/verify.py";PAIR_SHA="6404e32d076f01a08ed9f10bda61aabaab393cf86a966ea11c4e79710d298730"
GATE="ci/k2-note-source-gate-draft/notes-source.patch";GATE_SHA="867905cbcf2f486acba05ad0822cf015956fe26e5f119fe6b90eabe0cfd0d050"
FORMAL="692f39746d0020579e37537b833c1c35ea4478bb5d2cd36cc0acb68368393d13"
GATED="7b954d87559ad970d74b08f39203c05996019b7226b0cddab10eb648120dacda"
PRE="b7e2877525d3d04c8ae76838b468bfda0c9bbd74976ed10eaecf6c632a1aacdd";POST="03f759254c35fbaa19afeafc1514a641f216fd6702733b71a550c33209f2a08b"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def once(t,a,b):
    need(t.count(a)==1,"exact selector source anchor");return t.replace(a,b,1)
def base(repo):
    need(git(repo,"rev-parse",AUDIT+"^{tree}").decode().strip()==TREE,"exact audit tree")
    raw=git(repo,"show",BASE+":"+PATH);need(sha(raw)==FORMAL and raw==git(repo,"show",AUDIT+":"+PATH),"exact formal source")
    pair=git(repo,"show",AUDIT+":"+PAIR);gate=git(repo,"show",AUDIT+":"+GATE)
    need(sha(pair)==PAIR_SHA and sha(gate)==GATE_SHA,"exact independent prior sources")
    body=gate.decode().split("@@ -569,9 +569,11 @@\n",1)[1]
    a="".join(x[1:] for x in body.splitlines(keepends=True) if x.startswith((" ","-")))
    b="".join(x[1:] for x in body.splitlines(keepends=True) if x.startswith((" ","+")))
    gated=once(raw.decode(),a,b);need(sha(gated.encode())==GATED,"exact prior note source gate")
    m=types.ModuleType("paired_preview");exec(compile(pair,PAIR,"exec"),m.__dict__)
    out=m.transform(gated)
    need(sha(out.encode())==PRE,"exact ordered prior paired/gate preview");return out
HELPER=r'''
    private enum ListActionScope: Equatable { case legacy, scoped, ambiguous }

    private func listActionScopes(_ addresses: [PageAddress]) -> [PageAddress: ListActionScope] {
        let byPage = Dictionary(grouping: addresses, by: \.page)
        var result = [PageAddress: ListActionScope]()
        for rows in byPage.values {
            let byAddress = Dictionary(grouping: rows, by: { $0 })
            for (address, copies) in byAddress {
                if copies.count != 1 { result[address] = .ambiguous }
                else { result[address] = rows.count > 1 ? .scoped : .legacy }
            }
        }
        return result
    }

    private func listActionID(_ address: PageAddress, verb: String) -> String {
        // Framed exact semantic components; canonical equivalence matches
        // Swift String equality. Neither quote nor note text participates.
        let key = address.book.precomposedStringWithCanonicalMapping
        let fields = ["atlas-list-v1", key, String(address.page), verb]
        let framed = fields.map { "\($0.utf8.count):\($0)" }.joined()
        let digest = SHA256.hash(data: Data(framed.utf8))
            .map { String(format: "%02x", $0) }.joined()
        return "atlas-list-\(verb)-v1-\(digest)"
    }

    @ViewBuilder private func listActions(_ hit: KnowledgeMap.Passage, _ quote: String,
                                         scope: ListActionScope?) -> some View {
        if evidence != nil {
            actions(hit, quote)
        } else if scope == .ambiguous || scope == nil {
            Text("出处重复，暂不可选择").foregroundStyle(palette.silver)
        } else {
            actions(hit, quote, listScoped: scope == .scoped)
        }
    }

'''
def transform(t):
    need(sha(t.encode())==PRE,"exact predecessor")
    anchor='    private func actions(_ hit: KnowledgeMap.Passage, _ quote: String, subject: String? = nil,\n                         paired: Bool = false) -> some View {'
    t=once(t,anchor,HELPER.lstrip("\n")+anchor.replace("paired: Bool = false","paired: Bool = false, listScoped: Bool = false"))
    t=once(t,'pairedActionLabel(noteAction, enabled: scoped,','pairedActionLabel(noteAction, enabled: scoped || listScoped,')
    t=once(t,r'.accessibilityIdentifier(scoped ? pairedActionID(hit.address, verb: "write") : "write-\(hit.address.page + 1)")',
        r'.accessibilityIdentifier(listScoped ? listActionID(hit.address, verb: "write") : (scoped ? pairedActionID(hit.address, verb: "write") : "write-\(hit.address.page + 1)"))')
    t=once(t,'pairedActionLabel(openAction, enabled: scoped,','pairedActionLabel(openAction, enabled: scoped || listScoped,')
    t=once(t,r'?? (scoped ? pairedActionID(hit.address, verb: "open") : "source-\(hit.address.page + 1)"))',
        r'?? (listScoped ? listActionID(hit.address, verb: "open") : (scoped ? pairedActionID(hit.address, verb: "open") : "source-\(hit.address.page + 1)")))')
    t=once(t,'    private var notes: some View {\n        ScrollView {','    private var notes: some View {\n        let scopes = listActionScopes(graph.notes.map(\\.address))\n        return ScrollView {')
    t=once(t,'                            actions(hit, quote)\n                        }\n                    }\n                    .padding(16)',
        '                            listActions(hit, quote, scope: scopes[hit.address])\n                        }\n                    }\n                    .padding(16)')
    t=once(t,'    private var excerpts: some View {\n        ScrollView {','    private var excerpts: some View {\n        let scopes = listActionScopes(graph.takeaways.map(\\.source.address))\n        return ScrollView {')
    t=once(t,'                            actions(item.source, item.quote)\n','                            listActions(item.source, item.quote, scope: scopes[item.source.address])\n')
    need(sha(t.encode())==POST,"exact list-only successor");return t
def model(addresses):
    # Normalized equality models Swift String canonical equivalence, not UI.
    keys=[(unicodedata.normalize("NFC",k),p) for k,p in addresses];result={}
    for k,p in keys:
        if keys.count((k,p))>1:result[k,p]="ambiguous"
        elif sum(q==p for _,q in keys)>1:result[k,p]="scoped"
        else:result[k,p]="legacy"
    return result
def selector(key,page,verb):
    fields=("atlas-list-v1",unicodedata.normalize("NFC",key),str(page),verb)
    framed=b"".join(str(len(v.encode())).encode()+b":"+v.encode() for v in fields)
    return "atlas-list-"+verb+"-v1-"+sha(framed)
