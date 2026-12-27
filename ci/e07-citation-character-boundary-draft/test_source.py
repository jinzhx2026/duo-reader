"""Exact source gate and projection; no Foundation Models/Swift/device."""
import hashlib,importlib.util,subprocess as sp,sys,tempfile,unittest,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve();DIR="ci/e07-citation-character-boundary-draft"
BASE="cf3206349d34e259220dfa3bb4ac1e086d347f37"
FILES=("README.md","check.py","manifest.json","citation-character-boundary.patch","CitationCharacterBoundaryTests.swift","test_source.py")
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def module(path):
    s=importlib.util.spec_from_file_location("e07_citation_boundary",path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Tests(unittest.TestCase):
    def test_actual_exact_same36_and_unchanged_consumers(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git(root,"checkout","-q","--detach",BASE);dest=root/DIR;dest.mkdir()
            for n in FILES:shutil.copyfile(HERE/n,dest/n)
            git(root,"add",DIR);git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","isolated E07 citation candidate")
            ref=git(root,"rev-parse","HEAD").decode().strip();c=module(dest/"check.py")
            before=git(root,"status","--porcelain","--untracked-files=all")
            m,initial,final,fixture=c.load(root,ref)
            self.assertEqual(len(initial),36);self.assertEqual(m["newMapSHA"],"9a19258af5c49bd71a1dc05d6e4a1da2f5bc6f0e3b79a1afe043caccc0a25e7e")
            self.assertEqual({n:sha(v) for n,v in final.items() if n!=c.PRODUCT},{n:h for n,h in m["oldMap"].items() if n!=c.PRODUCT})
            code=final[c.PRODUCT].decode()
            self.assertIn("Self.containsExact(firstPrompt, a), Self.containsExact(secondPrompt, b)",code)
            self.assertIn("String(first.quote.prefix(420))",code)
            self.assertIn("(3...24).contains(a.count), (3...24).contains(b.count)",code)
            self.assertIn("(1...160).contains(insight.count)",code)
            actual_card=final["DuoReader/AtlasCard.swift"].decode();actual_check=final["DuoReader/AtlasTopicCheck.swift"].decode()
            self.assertIn("LocalInsightPair.containsExact(source.text.pages[slot], hit.quote(for: topic))",actual_check)
            self.assertIn("ticket.pair.formatted(first: answer.first, second: answer.second, insight: answer.insight)",actual_card)
            self.assertIn('model.supportsLocale(Locale(identifier: "zh-Hans"))',actual_card)
            self.assertIn("guard await verified(ticket), request.permits(ticket, in: context)",actual_card)
            self.assertIn("guard await verified(ticket) else { return }",actual_card)
            self.assertIn("LanguageModelSession(instructions:",actual_card)
            for network in ("URLSession","https://","http://","OpenAI","cloudFallback"):
                self.assertNotIn(network,actual_card)
            self.assertIn("context.consent == ticket.consent && context.pair == ticket.pair",code)
            self.assertIn("context.available && context.active && !context.cancelled",code)
            self.assertIn("actual.formatted(first: partialStart",fixture.decode())
            self.assertIn('second: partialEmoji',fixture.decode())
            self.assertIn('joined + "；甲乙👨。"',fixture.decode())
            for p in (dest/"citation-character-boundary.patch",dest/"CitationCharacterBoundaryTests.swift",root/c.PRODUCT,root/"DuoReader/AtlasTopicCheck.swift"):
                raw=p.read_bytes() if p.exists() else None;p.write_bytes((raw or b"unexpected")+b"\n")
                with self.subTest(path=p),self.assertRaises(RuntimeError):c.load(root,ref)
                if raw is None:p.unlink()
                else:p.write_bytes(raw)
            unexpected=root/c.PRODUCT;unexpected.symlink_to("missing-local-insight")
            with self.assertRaises(RuntimeError):c.load(root,ref)
            unexpected.unlink()
            self.assertEqual(git(root,"status","--porcelain","--untracked-files=all"),before)
    def test_literal_projection_raw_partial_and_later_valid(self):
        # Explicit source-derived UTF8/Character-boundary projection only.
        # Actual Swift fixture and its Character semantics remain unexecuted.
        cases=[
            (["甲","e\u0301","乙","丙","丁"],"\u0301乙丙",True,False),
            (["甲","e\u0301","乙","丙","丁"],"é乙丙",False,False),
            (["甲","e\u0301","乙","丙","丁"],"e\u0301乙丙",True,True),
            (["甲","乙","e\u0301","丙"],"甲乙e",True,False),
            (["甲","乙","👨‍👩‍👧‍👦","丙","丁"],"甲乙👨",True,False),
            (["甲","乙","👨‍👩‍👧‍👦","丙","丁"],"👦丙丁",True,False),
            (["甲","乙","👨‍👩‍👧‍👦","丙","丁"],"甲乙👨‍👩‍👧‍👦",True,True),
            (["甲","乙","👨‍👩‍👧‍👦","；","甲","乙","👨","。"],"甲乙👨",True,True),
            (["甲","乙","丙"],"甲乙丙",True,True),
        ]
        for graphemes,quote,old_want,new_want in cases:
            source="".join(graphemes).encode();needle=quote.encode()
            bounds=[0]
            for grapheme in graphemes:bounds.append(bounds[-1]+len(grapheme.encode()))
            old=bool(needle) and needle in source
            corrected=bool(needle) and any(source.startswith(needle,start) and start+len(needle) in bounds for start in bounds)
            self.assertEqual((old,corrected),(old_want,new_want))
if __name__=="__main__":unittest.main()
