"""Exact reversible one-path printed page decoration; no product mutation."""
import difflib,hashlib,subprocess as sp,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE='9925c97a7a7d2ca27b22e2fee28a4c1756d10a90'
FILE='DuoReader/SpreadReader.swift';OWNER='ci/e02-printed-page-scope-draft/PrintedPageChecks.swift'
PRE='2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0';POST='de6471f4c7f86cf2a2fae9c910ad3bfb003ecf1e66e42679de444999ea28b0d7'
OWNERSHA='b3bdfe3016663058832dfa5b6194bc1224bea3dee2037ac7432ef1a0afa95853'
PINS={'page-decoration.patch':'c345aaa4942374d3d58e1bbab8e26672bbaf8f0aa6e325a61e85dc0fee8b9821','PrintedPageDecoration.swift.txt':'b4d5a08b49d4652d7fd14649965114c0f25c0839db6778b7bc49c338cfd21edb','PrintedPageDecorationChecks.swift':'1fdfc8b58424050408bda2e8a83b0bbcabbde7ecfb05038e20fe77bb5f3d706d'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=30)
def exact(n):
    p=HERE/n;raw=p.read_bytes()
    if p.resolve()!=p or not p.is_file() or p.stat().st_nlink!=1 or sha(raw)!=PINS[n]:raise ValueError('exact input '+n)
    return raw
def transform(raw,helper):
    if sha(raw)!=PRE:raise ValueError('exact stock source')
    changes=[
      ('import CoreText\n\n','import CoreText\n\n'+helper+'\n'),
      ('private func printedText(_ i: Int, body text: String) -> Text {','private func printedText(_ i: Int, body text: String, citationMatch: Bool, noteMatch: Bool) -> Text {'),
      ('if here, let citation, let range = body.range(of: citation.quote) {','if here, citationMatch, let citation, let range = PrintedPageDecoration.range(for: citation.quote, in: body, source: text) {'),
      ('if let note = annotations[i], let range = body.range(of: note.quote) {','if noteMatch, let note = annotations[i], let range = PrintedPageDecoration.range(for: note.quote, in: body, source: text) {'),
      ('            let blocks = Array(paragraphs.components(separatedBy: compact ? "\\n" : "\\n\\n").enumerated())\n','            let blocks = Array(paragraphs.components(separatedBy: compact ? "\\n" : "\\n\\n").enumerated())\n            let citationHere = citation?.address == PageAddress(book: book.storageKey, page: i)\n            let decoration = citationHere || annotations[i] != nil\n                ? PrintedPageDecoration(source: book.pages[i], heading: heading, compact: compact, blocks: blocks.map { $0.element }) : nil\n            let citationBlock = citationHere ? citation.flatMap { decoration?.block(for: $0.quote) } : nil\n            let noteBlock = annotations[i].flatMap { decoration?.block(for: $0.quote) }\n'),
      ('                    printedText(i, body: block)','                    printedText(i, body: block, citationMatch: citationBlock == number, noteMatch: noteBlock == number)')]
    src=raw.decode();post=src
    for a,b in changes:
        if post.count(a)!=1:raise ValueError('exact source anchor')
        post=post.replace(a,b,1)
    before=post
    for a,b in reversed(changes):
        if before.count(b)!=1:raise ValueError('exact reverse anchor')
        before=before.replace(b,a,1)
    if before!=src or sha(post.encode())!=POST:raise ValueError('exact reversible postimage')
    return post.encode()
class Tests(unittest.TestCase):
 def test_exact_owner_and_one_product_path(self):
    git('merge-base','--is-ancestor',BASE,'HEAD')
    raw=git('show','HEAD:'+FILE);self.assertEqual(raw,git('show',BASE+':'+FILE));self.assertEqual(raw,(REPO/FILE).read_bytes())
    owner=git('show',BASE+':'+OWNER);self.assertEqual(sha(owner),OWNERSHA);self.assertEqual(owner,git('show','HEAD:'+OWNER))
    helper=exact('PrintedPageDecoration.swift.txt').decode()
    text=owner.decode();part=text[text.index('// Printed quote locations'):text.index('\n\nstruct PrintedPage')].rstrip()+'\n'
    self.assertTrue(helper.startswith(part+'\n'))
    post=transform(raw,helper);self.assertEqual(sha(post),POST)
    diff='diff --git a/'+FILE+' b/'+FILE+'\n'+''.join(difflib.unified_diff(raw.decode().splitlines(True),post.decode().splitlines(True),fromfile='a/'+FILE,tofile='b/'+FILE))
    self.assertEqual(diff.encode(),exact('page-decoration.patch'))
    sp.run(['git','-C',str(REPO),'apply','--check',str(HERE/'page-decoration.patch')],check=True,timeout=30)
 def test_layout_scope_and_existing_behavior(self):
    raw=git('show','HEAD:'+FILE);helper=exact('PrintedPageDecoration.swift.txt').decode();post=transform(raw,helper).decode()
    for token in ('let text = book.pages[i].components(separatedBy: "\\n\\n")','let heading = text.count > 1 ? text[0] : ""','let paragraphs = heading.isEmpty ? book.pages[i] : text.dropFirst().joined(separator: compact ? "\\n" : "\\n\\n")','let blocks = Array(paragraphs.components(separatedBy: compact ? "\\n" : "\\n\\n").enumerated())','body[rest].range(of: term)','body[range].backgroundColor','body[range].underlineStyle','onQuote?(i, block)'):
        self.assertEqual(post.count(token),raw.decode().count(token),token)
    for token in ('pageMatches.count == 1','range.lowerBound + local == pageOffset','bytes[range].elementsEqual(block.utf8)','String(body.characters).utf8.elementsEqual(source.utf8)','matches.count == 1','mapped.end == piece.upperBound'):
        self.assertIn(token,helper)
    fixture=exact('PrintedPageDecorationChecks.swift').decode()
    for token in ('heading.isEmpty ? source : text.dropFirst().joined','blocks: ["乙。","甲。"]','blocks: ["甲é。"]','甲。\\n\\n甲。','source: "标题\\n\\n 甲。 "','styled == copy'):
        self.assertIn(token,fixture)
    for wrong in (raw+b'\n',post.encode(),raw.replace(b'body.range(of: citation.quote)',b'bad',1)):
        with self.assertRaises(ValueError):transform(wrong,helper)
if __name__=='__main__':unittest.main()
