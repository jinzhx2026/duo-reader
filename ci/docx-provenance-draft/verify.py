from pathlib import Path
import subprocess, hashlib, base64, zipfile, io
sha=lambda v: hashlib.sha256(v).hexdigest()
d=Path(__file__).parent
patch=d/'provenance.patch'
assert sha(patch.read_bytes())=='9d251c8ac7ae28e4ae95743e9431ddee8648162533ab45bcda7cc03420aa852c'
print('PATCH OK',sha(patch.read_bytes()))
for p,pre,post in (
('CollectionPassages.swift','766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9','d4c5ee66195bddaa19cb2bbe0e37dcd87ff605df286ca534363640c6c6cffe62'),
('CollectionStore.swift','3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d','072b9226d796d892f352ff004bc237c7ace6a907c0cfca371f502638a752f8aa'),
('AtlasBookDirectory.swift','fe96957efa2f8a9d60bf0b54a40f4117357b1174b0b7c9ff7b431c523b7abefc','e3da8ff5c6b8c480d80320c48404b19c08ff94c04d5da386a1608accc274665f'),
('CitationReview.swift','11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c','220085b2e7cee2899f7da36c46d351b3c181d28278baba334d634a2542a7a8ec'),
('PassageSearchView.swift','1534f4ad8ca04081b9b68220f35908898a5b9aa2a86a4876189e737a977e6e2c','b70a8b293a10c6a11ab1b80c3b45a6d2fc876c380d0919a9425a4923d40de18b')):
 src=Path('DuoReader')/p
 v=sha(src.read_bytes())
 assert v in (pre,post),(p,v)
 print(p,'PRE' if v==pre else 'POST',v)
b=base64.b64decode(Path('ci/docx-sdk273/Harbor.b64').read_bytes())
x=bytearray(b)
x[x.index(b'PK\x01\x02')+12]^=1
assert len(b)==len(x)==34090
assert sha(b)=='8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2'
assert sha(x)=='3c42f2bf40bb2ac9a4ebe61dde2357047538c8f7e728287d505e81b6a3bbfb6f'
with zipfile.ZipFile(io.BytesIO(b)) as a,zipfile.ZipFile(io.BytesIO(x)) as z:
 assert a.testzip() is None and z.testzip() is None
 for name in ['word/document.xml','word/footnotes.xml']:
  assert a.read(name)==z.read(name)
print('FIXTURE OK',sha(b),sha(x))
