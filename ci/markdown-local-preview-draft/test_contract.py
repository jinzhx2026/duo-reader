"""Linux synthetic design oracle plus exact formal admission assertions; not Swift parity."""
import hashlib, pathlib, re, subprocess, sys, tempfile, unittest

ROOT=pathlib.Path(sys.argv.pop(1)).resolve()
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
def blob(path):
 return subprocess.check_output(['git','--no-replace-objects','-C',str(ROOT),'show',FORMAL+':'+path],timeout=20).decode()
def view(raw,adaptive=False):
 if not raw or len(raw)>1<<20: raise ValueError('bounds')
 text=raw.decode('utf-8','strict')
 if '\0' in text or not any(not c.isspace() and c!='\ufeff' for c in text):raise ValueError('invalid')
 if not adaptive:return text
 text=text.replace('\r\n','\n').replace('\r','\n').removeprefix('\ufeff')
 if text.count('\n')>=20_000:raise ValueError('lines')
 rows=[];fence=None
 for line in text.split('\n'):
  trimmed=line.strip(' \t')
  m=re.match(r'^(`{3,}|~{3,})',trimmed)
  if m:
   n=m[0]
   if fence and n[0]==fence[0] and len(n)>=fence[1] and not trimmed[len(n):].strip(' \t'): fence=None
   elif not fence:fence=(n[0],len(n))
   rows.append((line,None));continue
  m=None if fence else re.fullmatch(r'(#{1,6}) (.+)',line)
  rows.append((m[2],len(m[1])) if m and any(not c.isspace() for c in m[2]) else (line,None))
 return rows

class Test(unittest.TestCase):
 def test_exact_formal_route_not_product_markdown(self):
  self.assertIn('["txt", "epub", "pdf", "docx"].contains(ext)',blob('Config/Inbox.swift'))
  self.assertIn('["epub","txt","pdf","docx"].contains(url.pathExtension)',blob('DuoReader/CollectionStore.swift'))
  self.assertIn('var types = [UTType(filenameExtension: "epub") ?? .data, .plainText, .pdf]',blob('DuoReader/PersonalShelf.swift'))
  self.assertIn('let ext = url.pathExtension.lowercased()',blob('DuoReader/ImportedBook.swift'))
 def test_original_roundtrip_and_distinct_opt_in(self):
  raw='\ufeff# 港口  \r\n\r\n正文 / **标记**\r\n'.encode()
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'book.md';p.write_bytes(raw);h=hashlib.sha256(raw).digest()
   self.assertEqual(view(p.read_bytes()).encode(),raw)
   rows=view(p.read_bytes(),True)
   self.assertEqual(rows,[('港口  ',1),('',None),('正文 / **标记**',None),('',None)])
   self.assertEqual(hashlib.sha256(p.read_bytes()).digest(),h)
 def test_literal_no_fetch_or_active_content_contract(self):
  lines=['![scan](https://example.invalid/a.png)','[x](javascript:alert(1))','<img src="file:///private/data">','<script>throw 1</script>','![path](/etc/passwd)']
  self.assertEqual(view('\n'.join(lines).encode(),True),[(line,None) for line in lines])
  raw=pathlib.Path(__file__).with_name('MarkdownPreview.swift').read_text()
  for forbidden in ('URLSession','WebView','AttributedString','Link(','FileHandle','Data(contentsOf:','Process('): self.assertNotIn(forbidden,raw)
  self.assertIn('mode: Mode = .source',raw)
 def test_fences_indents_blank_half_and_empty_header(self):
  text='  ~~~~test\n# stays literal\n~~~\n## still literal\n~~~~\n## heading\n    # code\n####### no\n#  '
  rows=view(text.encode(),True)
  self.assertEqual(rows[1:4],[('# stays literal',None),('~~~',None),('## still literal',None)])
  self.assertEqual(rows[5:], [('heading',2),('    # code',None),('####### no',None),('#  ',None)])
 def test_reject_malformed_utf8_nul_bounds_and_blank(self):
  for raw in (b'\xff',b'x\0x',b'\r\n\x20',b'',b'x'*(1+(1<<20))):
   with self.assertRaises(ValueError):view(raw)
  with self.assertRaises(ValueError):view(b'x'+b'\n'*20_000,True)
  self.assertEqual(view(b'x'+b'\n'*20_000)[0],'x')
if __name__=='__main__':unittest.main()
