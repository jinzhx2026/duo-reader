"""Exact source-only SpreadReader quote highlight patch replay."""
import difflib,hashlib,subprocess as sp,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
FILE='DuoReader/SpreadReader.swift';BASE='d0d3889a8e7c3044d7d764018e6f4ee05d876868'
PRE='2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0'
POST='040c88a8c97bbdf5eb87cad33cad13416533867355cf8ea6c2bc91de02e4acb7'
PINS={'PrintedQuoteRange.swift.txt':'7715f44ac29b2ef35123b2d6d5db8ca8f5b7aef4c56d6bebc5960d6d3faefb51','PrintedQuoteRangeTests.swift':'55957842be7ba502825b06b3d35bdf502fcb9fe34c6d2bc33ec65734fef63d71','printed-range.patch':'715e9db735db6e6eb6bb96fcf2d6e120a6576fbb04fbcdf0be6444295574ce38'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=30)
def exact(n):
    p=HERE/n;raw=p.read_bytes()
    if p.resolve()!=p or not p.is_file() or p.stat().st_nlink!=1 or sha(raw)!=PINS[n]:raise ValueError('exact input '+n)
    return raw
def transform(raw,helper):
    if sha(raw)!=PRE:raise ValueError('exact old product source drift')
    text=raw.decode();anchor='import CoreText\n\n'
    if text.count(anchor)!=1:raise ValueError('exact helper anchor')
    changed=text.replace(anchor,anchor+helper+'\n',1)
    for old,new in (('body.range(of: citation.quote)','PrintedQuoteRange.unique(citation.quote, in: body)'),('body.range(of: note.quote)','PrintedQuoteRange.unique(note.quote, in: body)')):
        if changed.count(old)!=1:raise ValueError('exact quote call anchor')
        changed=changed.replace(old,new,1)
    before=changed.replace(helper+'\n','',1).replace('PrintedQuoteRange.unique(citation.quote, in: body)','body.range(of: citation.quote)',1).replace('PrintedQuoteRange.unique(note.quote, in: body)','body.range(of: note.quote)',1)
    if before!=text or sha(changed.encode())!=POST:raise ValueError('exact reversible postimage')
    return changed.encode()
class Tests(unittest.TestCase):
    def test_exact_single_product_path(self):
        raw=git('show','HEAD:'+FILE);self.assertEqual(raw,git('show',BASE+':'+FILE));git('merge-base','--is-ancestor',BASE,'HEAD')
        self.assertEqual(raw,(REPO/FILE).read_bytes())
        helper=exact('PrintedQuoteRange.swift.txt').decode();post=transform(raw,helper)
        self.assertEqual(sha(post),POST)
        expected='diff --git a/'+FILE+' b/'+FILE+'\n'+''.join(difflib.unified_diff(raw.decode().splitlines(True),post.decode().splitlines(True),fromfile='a/'+FILE,tofile='b/'+FILE))
        self.assertEqual(expected.encode(),exact('printed-range.patch'))
        sp.run(['git','-C',str(REPO),'apply','--check',str(HERE/'printed-range.patch')],check=True,timeout=30)
    def test_scope_and_mutation(self):
        raw=git('show','HEAD:'+FILE);helper=exact('PrintedQuoteRange.swift.txt').decode();post=transform(raw,helper).decode()
        for token in ('body[rest].range(of: term)','body[range].backgroundColor','body[range].underlineStyle','let here = citation?.address == PageAddress(book: book.storageKey, page: i)'):
            self.assertEqual(post.count(token),raw.decode().count(token))
        for token in ('bytes.elementsEqual(String(chars).utf8)','let lower = boundaries[end - needle.count]','let upper = boundaries[end]','String(chars[candidate]).utf8.elementsEqual(needle)','guard found == nil','matched = prefix[matched - 1]'):
            self.assertIn(token,helper)
        fixture=exact('PrintedQuoteRangeTests.swift').decode()
        for case in ('canonical-alias','alias-before-exact','partial-before-exact','partial-ZWJ','whole-ZWJ','overlapping-duplicate','long-prefix','style boundaries'):
            self.assertIn(case,fixture)
        for wrong in (raw+b'\n',post.encode(),raw.replace(b'body.range(of: citation.quote)',b'bad',1)):
            with self.assertRaises(ValueError):transform(wrong,helper)
if __name__=='__main__':unittest.main()
