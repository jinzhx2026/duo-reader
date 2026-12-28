"""Pinned source + synthetic A06 dual-book receipt contract regression."""
import ast, copy, hashlib, json, pathlib, plistlib, subprocess as sp, sys, types, unittest
import isolation as x
REPO=pathlib.Path(sys.argv.pop(1)).resolve()
REF="0b78d32e23ecefcbf0e9c94340d72cfd6d10b39d"
PINS={
"ci/a06-owned-cold-native-draft/native.py":"b1cc1ef734aad85faf5d85c2f56667a73719079dcbc96fc2cda8b7be216eb8f4",
"ci/a06-owned-cold-native-v4-draft/OwnedReadingAppearanceColdTests.swift":"bb7c311ec3802db2247591185076cfa48eea06b11109b75404d06b281e9c7f10",
"ci/a06-owned-appearance-ordered-draft/owned-appearance-after-second-batch.patch":"04465cb55a3c2b91d8ff6c7dc9d596477932931092afb4f334b0b2c38568c8c5",
"DuoReader/ImportedBook.swift":"b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f",
"DuoReader/ReadingRecord.swift":"40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061",
"DuoReader/ReaderScreen.swift":"da49f53e2b7853895560c5be9689604429e483f4a939a83550a28b30a8d0cd76",
"DuoReader/PersonalShelf.swift":"baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89",
}
def blob(path):
 raw=sp.check_output(["git","--no-replace-objects","-C",str(REPO),"show",REF+":"+path],timeout=30)
 assert hashlib.sha256(raw).hexdigest()==PINS[path]
 return raw
D="01234567-0123-4567-890a-bcdef0123456";I="abcdef01-2345-6789-0123-456789abcdef"
def key(letter):return "owned."+x.BOOKS[letter]["digest"]
def fixtures():
 archives={b["digest"]+".txt":b["raw"] for b in x.BOOKS.values()}
 catalog=json.dumps({"volumes":[{"id":b["digest"],"title":b["title"],"file":b["digest"]+".txt"} for b in x.BOOKS.values()]}).encode()
 rows=[]
 for i,(stage,letter,ap,b_read,cold) in enumerate(x.STAGES):
  points,paper,dim=ap
  prefs={"desk.points":points,"desk.stock":paper,"desk.dim":dim,"desk.flowDefault":True,"desk.flowPoints":26}
  for l,b in x.BOOKS.items():
   if l=="B" and not b_read:continue
   prefs[key(l)+".paragraph"]=b["target"]
   prefs[key(l)]=json.dumps({"page":b["target"],"paragraphCount":len(b["lines"]),"visited":[0],"bookmarks":[]}).encode()
  ui=None
  if letter:
   b=x.BOOKS[letter]
   ui={"digest":b["digest"],"id":"owned-ink-"+str(b["target"]),"label":b["lines"][b["target"]],"hittable":True,"frame":[8,100,260,100],"viewport":[0,0,320,600],"appearance":f"{points} 磅 · {paper} · {round((1-dim)*100)}%"}
  rows.append(dict(stage=stage,epoch=i+1,device=D,installation=I,pids=[] if stage=="terminated" else [22 if cold else 11],prefs=plistlib.dumps(prefs,fmt=plistlib.FMT_BINARY if i%2 else plistlib.FMT_XML),archives=archives.copy(),catalog=catalog,ui=ui))
 return rows
def prior_appearance(raw):
 # Execute only the exact legacy appearance function + duplicate dictionary
 # from the pinned source, with a synthetic bytes provider.
 tree=ast.parse(blob("ci/a06-owned-cold-native-draft/native.py"))
 nodes=[n for n in tree.body if getattr(n,"name",None) in ("appearance","UniqueDict")]
 assert len(nodes)==2
 ns=dict(plistlib=plistlib,math=__import__("math"),BUNDLE="com.jin.duoreader",
         d09=types.SimpleNamespace(evidence_file=lambda *args:raw),need=lambda v,m:x.need(v))
 exec(compile(ast.Module(body=nodes,type_ignores=[]),"pinned-appearance","exec"),ns)
 return ns["appearance"](pathlib.Path("/synthetic"))
class Cases(unittest.TestCase):
 def setUp(self):self.rows=fixtures()
 def reject(self):
  with self.assertRaises((ValueError,KeyError,TypeError)):x.verify(self.rows)
 def mutate(self,stage,change):
  p=x.raw_plist(self.rows[stage]["prefs"]);change(p);self.rows[stage]["prefs"]=plistlib.dumps(p)
 def test_source_and_fixture_contract(self):
  sources={p:blob(p) for p in PINS}
  old=sources["ci/a06-owned-cold-native-v4-draft/OwnedReadingAppearanceColdTests.swift"]
  self.assertIn(b'let owned = reader.buttons["owned-OrbitHarbor"]',old)
  self.assertIn(b'for (i, text) in ["',old)
  patch=sources["ci/a06-owned-appearance-ordered-draft/owned-appearance-after-second-batch.patch"]
  for s in (b'if readingScope.allowsLayout { newFlow = false; flowPoints = 20 }',b'ReaderServiceDesk(start: .page, readingScope: .ownedText)',b'@AppStorage("desk.points")'):
   self.assertIn(s,patch)
  personal=sources["DuoReader/PersonalShelf.swift"]
  for s in (b'reading.page = i',b'UserDefaults.standard.set(i, forKey: key)',b'volume.storageKey + ".paragraph"'):
   self.assertIn(s,personal)
  self.assertIn(b'prefix(350)',sources["DuoReader/ImportedBook.swift"])
  self.assertIn('case white = "瓷白"'.encode(),sources["DuoReader/ReaderScreen.swift"])
  self.assertEqual({l:(b["digest"],len(b["raw"])) for l,b in x.BOOKS.items()},
   {"A":("e65324daf33b491717c32779de1d1978249e31453135c1ea2e16f4174b8eee53",7776),
    "B":("01e55e8fab28c8e40e8f4654f5705d891aeeb4cb9d8515939a5080152a03b340",8424)})
  all_lines=[]
  for b in x.BOOKS.values():
   self.assertEqual(tuple(b["raw"].decode().splitlines()),b["lines"])
   self.assertTrue(all(0<len(s)<350 and s==s.strip() for s in b["lines"]))
   all_lines.extend(b["lines"])
  self.assertEqual(len(all_lines),len(set(all_lines)))
 def test_positive(self):self.assertTrue(x.verify(self.rows))
 def test_prior_ignores_flow_reset(self):
  self.mutate(1,lambda p:p.update({"desk.flowPoints":20,"desk.flowDefault":False}))
  self.assertEqual(prior_appearance(self.rows[1]["prefs"]),{"points":22,"paper":"薄荷","brightness":82})
  self.reject()
 def test_prior_ignores_wrong_position(self):
  self.mutate(1,lambda p:p.update({key("A")+".paragraph":0}))
  self.assertEqual(prior_appearance(self.rows[1]["prefs"]),{"points":22,"paper":"薄荷","brightness":82})
  self.reject()
 def test_cross_book_record(self):
  self.mutate(2,lambda p:p.update({key("B"):p[key("A")]}));self.reject()
 def test_unopened_book_seeded(self):
  self.mutate(0,lambda p:p.update({key("B")+".paragraph":27}));self.reject()
 def test_reset_not_global(self):
  self.mutate(4,lambda p:p.update({"desk.points":22}));self.reject()
 def test_wrong_source_text(self):
  self.rows[2]["ui"]["label"]=x.BOOKS["A"]["lines"][27];self.reject()
 def test_target_offscreen(self):
  self.rows[0]["ui"]["frame"]=[8,-4,260,100];self.reject()
 def test_wrong_catalog_file(self):
  cat=json.loads(self.rows[3]["catalog"]);cat["volumes"][1]["file"]=cat["volumes"][0]["file"];self.rows[3]["catalog"]=json.dumps(cat).encode();self.reject()
 def test_altered_original(self):
  arch=self.rows[7]["archives"];k=next(iter(arch));arch[k]=b"x"+arch[k][1:];self.reject()
 def test_cold_pid_and_install(self):
  for f in (lambda r:r[6].update(pids=[11]),lambda r:r[7].update(installation=D),lambda r:r[5].update(pids=[11])):
   self.rows=fixtures();f(self.rows);self.reject()
 def test_reordered_or_missing_checkpoint(self):
  self.rows[3],self.rows[4]=self.rows[4],self.rows[3];self.reject()
  self.rows=fixtures()[:-1];self.reject()
 def test_duplicate_json_record(self):
  self.mutate(0,lambda p:p.update({key("A"):b'{"page":0,"page":14,"paragraphCount":48,"bookmarks":[]}'}));self.reject()
if __name__=="__main__":unittest.main()
