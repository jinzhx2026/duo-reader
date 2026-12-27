"""Actual detached source reproduction and exact patch proof; no Swift/UI."""
import hashlib,importlib.util,re,subprocess as sp,sys,tempfile,unittest,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve();DIR='ci/e02-original-quote-draft'
BASE='fe8eac5ba4be78134886aecf473b4cb657437db0'
FILES=('README.md','check.py','manifest.json','exact-quote.patch','OriginalQuoteTests.swift','test_source.py')
def git(root,*a):return sp.check_output(['git','-C',str(root),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def module(path):
    s=importlib.util.spec_from_file_location('candidate_e02',path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Tests(unittest.TestCase):
    def test_actual_source_split_and_exact_overlay(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True)
            git(root,'checkout','-q','--detach',BASE);dest=root/DIR;dest.mkdir()
            for n in FILES:shutil.copyfile(HERE/n,dest/n)
            git(root,'add',DIR);git(root,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','isolated exact E02 candidate')
            ref=git(root,'rev-parse','HEAD').decode().strip();c=module(dest/'check.py')
            m,initial,final,fixture=c.load(root,ref)
            self.assertEqual(len(initial),37);self.assertEqual(m['newMapSHA'],'fe7e29e92efea8f793deec685c36e249b142046b79abb6ac908558174dc092f9')
            self.assertEqual({n:sha(v) for n,v in final.items() if n!=m['product']},m['oldMap'])
            old=git(root,'show',BASE+':'+m['product']).decode()
            self.assertIn('if let annotation, lines.contains(annotation.quote) { return annotation.quote }\n            return lines.first ?? heading',old)
            actual=git(root,'show',BASE+':DuoReader/LibraryTexts.swift').decode()
            first=re.search(r'static let harbor.*?pages: \[\s*"([^"]+)"',actual,re.S)[1].replace('\\n','\n')
            parts=first.split('\n\n')
            target=parts[2];self.assertEqual(target,'信封上是她自己的字。收信的地址却是一座早已停用的灯塔。')
            # Literal projection of real curated Chinese source and old splitter.
            self.assertIn('for i in text.indices where "。！？!?\\n".contains(text[i])',old)
            lines=[v.strip() for v in re.findall(r'[^。！？!?\n]*[。！？!?\n]|[^。！？!?\n]+$', '\n'.join(parts[1:])) if v.strip()]
            self.assertNotIn(target,lines)
            self.assertEqual(lines[0],'雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。')
            self.assertNotEqual(target,lines[0])
            reader=final['DuoReader/ReadingRecord.swift'].decode()
            self.assertIn('let quote = original[range].trimmingCharacters(in: .whitespacesAndNewlines)',reader)
            self.assertIn('return AnnotationTarget(page: page, quote: quote, offset: target)',reader)
            new=final[m['product']].decode()
            self.assertIn('if let fixedSourceOriginal { return fixedSourceOriginal }',new)
            self.assertIn('book.paragraphIDs == nil && annotation != nil',new)
            self.assertIn('text[start...].utf8.starts(with: quote.utf8)',new)
            self.assertIn('end == text.endIndex || text.indices.contains(end)',new)
            # Three other graph sections and old legacy/imported fallback untouched.
            self.assertIn('if let annotation, lines.contains(annotation.quote) { return annotation.quote }',new)
            self.assertEqual(old.split('static func imported(',1)[1].split('struct KnowledgeMap',1)[0],
                             new.split('static func imported(',1)[1].split('struct KnowledgeMap',1)[0])
            self.assertEqual(old.split('private static func sentences',1)[1],new.split('private static func sentences',1)[1])
            self.assertIn('note.original.utf8.elementsEqual(target.quote.utf8)',fixture.decode())
            self.assertIn('importedNote.original == "海面。"',fixture.decode())
            for path in (dest/'exact-quote.patch',dest/'OriginalQuoteTests.swift',root/m['product']):
                raw=path.read_bytes();path.write_bytes(raw+b'\n')
                with self.subTest(path=path),self.assertRaises(RuntimeError):c.load(root,ref)
                path.write_bytes(raw)
    def test_literal_projection_boundaries(self):
        # Explicit projection only; genuine Swift behavior requires future host.
        text='甲。Cafe\u0301。尾句。'
        byte_text=text.encode();valid=[0]
        for i,ch in enumerate(text):
            if ch=='\u0301':continue
            if i:valid.append(len(text[:i].encode()))
        valid.append(len(byte_text))
        def admits(quote):
            q=quote.encode()
            return bool(q) and any(byte_text.startswith(q,start) and start+len(q) in valid for start in valid)
        self.assertFalse(admits('Caf\u00e9。'));self.assertFalse(admits('\u0301。'))
        self.assertTrue(admits('Cafe\u0301。尾句。'));self.assertFalse(admits(''))
if __name__=='__main__':unittest.main()
