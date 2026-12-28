"""Read-only E02 stock vs prepared candidate, source route and target membership review."""
import hashlib,pathlib,subprocess as sp,sys,tempfile,types,unittest
REPO=pathlib.Path(sys.argv.pop(1)).resolve()
REF="0ce7a152aefb7c9ebbeb4419d5a830e1bfd5d7be"
BASE="568b90b2d6da719e215a4ddd68103bb761a08443"
LITERAL="ci/e02-literal-ax-interaction-inert/"
NOTE="ci/e02-fixed-page-note-acceptance-draft/E02FixedPageNoteTests.swift"
BLUE="ci/e02-unannotated-line0-blue-draft/E02FixedCitationBlueTests.swift"
PREBUILD="ci/e02-prebuild-source-list-draft/prebuild.py"
POSTBUILD="ci/e02-postbuild-source-list-draft/postbuild.py"
PATCH="ci/e02-printed-page-decoration-draft/page-decoration.patch"
PINS={
 LITERAL+"verify_stock.py":"5c473ca83344550bd30a15b63eae4e1adeb9df8872e8b8f072b069ff8ab9e9ad",
 LITERAL+"E02LiteralInteraction.swift":"0310bd206187967ba19ea0c55b7deaa34577d625bfbc7688fca259c846fd20d1",
 NOTE:"6cb17018f9cdfc1bdbde29289fbc30991c5a44c0a3aa520bed7eae34913ec1e2",
 BLUE:"891ef234de0f1049598bb91332d64d1376aa26ef9375728dcc0953da35a9a544",
 PATCH:"c345aaa4942374d3d58e1bbab8e26672bbaf8f0aa6e325a61e85dc0fee8b9821",
 PREBUILD:"555f6ce84dcc86be43beeb45e609c2c7db9acbebfdf2567502e7093aa8dbef15",
 POSTBUILD:"a25c378a39fdc2fcd94a7d96afde5f46daf614f2074db10ffaef9ee8863f8573",
 "DuoReader/StarAtlas.swift":"692f39746d0020579e37537b833c1c35ea4478bb5d2cd36cc0acb68368393d13",
 "DuoReader/ReadingNote.swift":"bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a",
 "DuoReader/KnowledgeMap.swift":"ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1",
 "DuoReader/SpreadReader.swift":"2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0",
}
POST="de6471f4c7f86cf2a2fae9c910ad3bfb003ecf1e66e42679de444999ea28b0d7"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*args):return sp.check_output(["git","--no-replace-objects","-C",str(REPO),*args],timeout=40)
def blob(path,ref=REF):
 raw=git("show",ref+":"+path);assert sha(raw)==PINS[path];return raw
def module(name,path):
 m=types.ModuleType(name);exec(compile(blob(path),path,"exec"),m.__dict__);return m
def names():
 return git("ls-tree","-r","--name-only",BASE,"--","DuoReader","Config","Share","DuoReaderUITests").decode().splitlines()
def digest(rows):return sha(("\n".join(sorted(rows))+"\n").encode())
class Checks(unittest.TestCase):
 def test_stock_then_patch_then_reverse(self):
  stock=module("stock",LITERAL+"verify_stock.py")
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);src=root/"DuoReader";src.mkdir()
   for n in stock.PINS:
    path="DuoReader/"+n
    self.assertEqual(blob(path),blob(path,BASE))
    (src/n).write_bytes(blob(path,BASE))
   stock.verify(src)
   p=root/"patch";p.write_bytes(blob(PATCH))
   def apply(*args):return sp.check_output(["git","apply",*args,str(p)],cwd=root,timeout=20)
   apply("--check","--whitespace=error")
   apply("--whitespace=error")
   self.assertEqual(sha((src/"SpreadReader.swift").read_bytes()),POST)
   with self.assertRaisesRegex(ValueError,"SpreadReader.swift: exact source mismatch"):stock.verify(src)
   for n in stock.PINS:
    if n!="SpreadReader.swift":self.assertEqual((src/n).read_bytes(),blob("DuoReader/"+n))
   apply("--reverse","--check");apply("--reverse");stock.verify(src)
 def test_literal_helper_topic_only_and_existing_cases_stronger(self):
  atlas=blob("DuoReader/StarAtlas.swift")
  topic=atlas.split(b"private func topicEvidence(",1)[1].split(b"private func pairedSources(",1)[0]
  notes=atlas.split(b"private var notes: some View",1)[1].split(b"private var excerpts: some View",1)[0]
  self.assertIn(b"atlas-topic-quote",topic);self.assertIn(b"hit.quote(for: topic.name)",topic)
  self.assertIn(b"let quote = hit.original",notes);self.assertIn(b"actions(hit, quote)",notes)
  self.assertNotIn(b"atlas-topic-quote",notes)
  literal=blob(LITERAL+"E02LiteralInteraction.swift")
  self.assertIn(b'unique(atlas.staticTexts, id: "atlas-topic-quote")',literal)
  self.assertIn(b'element.label.utf8.elementsEqual(expected.utf8)',literal)
  self.assertNotIn(b"app.frame.contains",literal)
  for path in (NOTE,BLUE):
   source=blob(path)
   self.assertNotIn(b"E02LiteralInteraction",source)
   self.assertIn(b"app.frame.contains(item.frame)",source)
   self.assertIn('source.label == "回到第 1 页"'.encode(),source)
   self.assertIn('《雾港来信》 · 第 1 页'.encode(),source)
   self.assertIn(b"atlas-close",source)
  note=blob(NOTE);blue=blob(BLUE)
  self.assertIn('"atlas-我的笔记"'.encode(),note);self.assertNotIn(b"atlas-topic-quote",note)
  self.assertIn(b"atlas-topic-quote",blue)
  self.assertIn(b'!app.buttons["atlas-next"].exists && !app.buttons["source-2"].exists',blue)
 def test_target_expansion_must_not_reuse_app_only_gate(self):
  p=module("prebuild",PREBUILD);all_names=names();wanted=p.expected(all_names)
  self.assertEqual({k:len(v) for k,v in wanted.items()},{"DuoReader":73,"BookShare":2,"DuoReaderUITests":16})
  stock=wanted["DuoReaderUITests"]
  paths=[f"DuoReaderUITests/{pathlib.Path(n).name}" for n in (NOTE,BLUE,LITERAL+"E02LiteralInteraction.swift")]
  self.assertFalse(set(paths)&stock)
  # Predicted path inventories only; no new target membership actually built.
  variants={"fixed":paths[:1],"blue":paths[1:2],"fixed+helper":[paths[0],paths[2]],"blue+helper":paths[1:],"both":paths[:2],"both+helper":paths}
  counts={}
  for label,extra in variants.items():
   rows=stock|set(extra);counts[label]=(len(rows),digest(rows))
   with self.assertRaises(ValueError):p.expected(all_names+extra)
  self.assertEqual({k:v[0] for k,v in counts.items()},{"fixed":17,"blue":17,"fixed+helper":18,"blue+helper":18,"both":18,"both+helper":19})
  self.assertEqual(len({v[1] for v in counts.values()}),len(counts))
  post=blob(POSTBUILD)
  self.assertIn(b'TARGETS=("DuoReader","BookShare")',post)
  self.assertIn(b'need(not list(inter.glob("**/DuoReaderUITests.build/**/*.SwiftFileList")))',post)
  print("PREDICTED XCT SOURCE INVENTORIES ONLY",counts)
if __name__=="__main__":unittest.main()
