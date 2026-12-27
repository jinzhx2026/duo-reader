"""Generate exact source fragments and synthetic fixture bytes; no Swift invocation."""
import base64, hashlib, json, subprocess, sys
from pathlib import Path
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
PINS={
 'DuoReader/PDFVolume.swift':'8c84c07f334dce8a4dc1eeb6c7649c3cce553dd68cb2c8f315308b96bef85fa3',
 'DuoReader/CollectionStore.swift':'3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d',
 'DuoReader/ShelfView.swift':'1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8',
}
A='a6b1ee916155dfbda20ab44d0231ee914ce64377f6dc7ff68bd93aabece73cf5'
B='44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2'
def sha(b): return hashlib.sha256(b).hexdigest()
def need(b,msg):
 if not b: raise ValueError(msg)
def git(repo,*a):
 return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=30)
def span(raw,a,b):
 need(raw.count(a)==raw.count(b)==1,'nonunique extraction boundary')
 x=raw.index(a);y=raw.index(b)
 need(x<y,'invalid extraction boundary')
 return raw[x:y]
def stage(repo,out):
 src={}
 for p,h in PINS.items():
  raw=git(repo,'show',BASE+':'+p)
  need(sha(raw)==h and git(repo,'show','HEAD:'+p)==raw,'drift: '+p)
  src[p]=raw
 pdf=src['DuoReader/PDFVolume.swift']; store=src['DuoReader/CollectionStore.swift']
 key=b'    var storageKey: String { "owned." + id }\n'
 need(store.count(key)==1,'exact owned digest key')
 extracts={
  'OWNED_KEY':key,
  'ANCHOR_SCHEMA_KEY_MODE':span(pdf,b'    private struct Anchor:',b'    private func select('),
  'SAVE':span(pdf,b'    private func save()',b'    private func load()'),
  'DECODE_CLAMP':span(pdf,b'            if let saved = UserDefaults.standard.data(forKey: key)',b'            document = pdf\n'),
  'PAGE_CHANGE':span(pdf,b'        if page != anchor.page',b'        lines = VolumePDF.blocks'),
  'EXISTING_LINE_GUARD':span(pdf,b'        if let line = anchor.line',b'        var record = ReadingRecord.load'),
 }
 template=Path(__file__).with_name('Harness.swift.in').read_bytes()
 for k,v in extracts.items():
  marker=('@@'+k+'@@\n').encode()
  need(template.count(marker)==1,'unexpected harness placeholder')
  template=template.replace(marker,v)
  need(template.count(v)==1 and (v in pdf or v in store),'source fragment changed during embedding')
 need(b'@@' not in template and b'import Foundation\n' in template and all(c not in template for c in (b'import PDFKit',b'import SwiftUI',b'Process(',b'URLSession')),'unexpected dependency')
 ar=git(repo,'show','HEAD:ci/pdf-d09/HarborMixed.pdf')
 br=base64.b64decode(b''.join(git(repo,'show','HEAD:ci/pdf-sdk273/Harbor-text.pdf.b64').splitlines()),validate=True)
 need(sha(ar)==A and sha(br)==B,'fixture drift')
 out.mkdir(mode=0o700)
 for name,raw in (('Harness.swift',template),(A+'.pdf',ar),(B+'.pdf',br)):
  with (out/name).open('xb') as f: f.write(raw)
 print(json.dumps({'sources':{k:sha(v) for k,v in src.items()},'formallyExtractedFragments':{k:sha(v) for k,v in extracts.items()},'harness':sha(template),'originals':{A:len(ar),B:len(br)},'swiftCompiled':False,'nativeRan':False},sort_keys=True))

if __name__=='__main__':stage(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
