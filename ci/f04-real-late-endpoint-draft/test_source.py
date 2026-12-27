"""Exact selected37 real source rendering + synthetic admission negatives. No native/ACK."""
import json,sys,tempfile,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import contract as c,prepare as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_product_and_donor_render(self):
  with tempfile.TemporaryDirectory() as t:
   out=Path(t)/'prepared';report=p.prepare(REPO,out)
   self.assertEqual(report['formalSelected37Map'],'6cee49270fef2c90bdc1e8f815a74064987a0cf00d7ad4e9c85f066ddf38dca9');self.assertFalse(report['actualAppCompile']);self.assertFalse(report['actualNativeTest'])
   self.assertEqual(len(report['files']),138);self.assertEqual(set(report['changed']),{'DuoReader/CitationReview.swift','DuoReaderUITests/F04LateEndpointTests.swift'})
   raw=(out/'product/DuoReader/CitationReview.swift').read_text()
   # The hook is reached only after original digest-checked open and eligible A,
   # before later candidates, with unmodified actual recheck algorithm.
   body=raw.split('private enum F04LateEndpointProbe',1)[0]
   a=body.index('let opened = try? VolumeSnapshot.open(source)');b=body.index('if let book = eligible');e=body.index('live[source.key] = (source, opened)');h=body.index('await F04LateEndpointProbe.awaitRelease');z=body.index('let proposed = proposals(books)')
   self.assertLess(a,b);self.assertLess(b,e);self.assertLess(e,h);self.assertLess(h,z)
   self.assertEqual(body.count('await F04LateEndpointProbe.awaitRelease'),1);self.assertIn('snapshot.matchesFile(source.file)',body);self.assertIn('#if DEBUG && targetEnvironment(simulator)',body)
   self.assertIn('try read(source.file, limit: 256) == changed',raw);self.assertIn('.write(to: request, options: .withoutOverwriting)',raw);self.assertNotIn('.write(to: source.file',raw);self.assertNotIn('ImportedBook.setObserver',raw)
   for id,title,text in c.ROWS:
    donor=(out/'donors'/id/'Courier.swift').read_text()
    self.assertIn(json.dumps(text,ensure_ascii=False)+'.utf8',donor);self.assertIn(title+'.txt',donor);self.assertIn('UIDocumentPickerViewController(forExporting: [source], asCopy: true)',donor);self.assertIn('== payload ? "bytes-confirmed"',donor)
   test=(out/'product/DuoReaderUITests/F04LateEndpointTests.swift').read_text()
   self.assertLess(test.index('com.jin.f04late.c'),test.index('com.jin.f04late.b'));self.assertLess(test.index('com.jin.f04late.b'),test.index('com.jin.f04late.a'))
   for s in ['verifyOriginalSource(donor)','collection-local','passage-search','passage-read','owned-ink-','A-dwell','B0-dwell','B1-dwell','C-dwell','library-atlas','atlas-citations','healthy-baseline','arm-late-list','late-only-BC','restore-A','restored-both']:
    self.assertIn(s,test)
   self.assertNotIn('UserDefaults',test);self.assertNotIn('seed',test);self.assertNotIn('sleep(',test)
   self.assertEqual(c.sha((out/'product/DuoReader/ImportedBook.swift').read_bytes()),report['files']['product/DuoReader/ImportedBook.swift'])
 def test_synthetic_request_rejection(self):
  nonce=str(uuid.uuid4()).upper();pid=123
  records={};catalog=[];originals=dict(zip(c.KEYS,c.RAW))
  for k,(_,title,t) in zip(c.KEYS,c.ROWS):
   rev='import-1:'+k[6:];paragraphs=t.splitlines()
   records[k]=json.dumps({'paragraphCount':len(paragraphs),'extracts':[dict(index=i,text=line,capturedRevision=rev,dwellRevision=rev) for i,line in enumerate(paragraphs)]}).encode()
   catalog.append(dict(id=k[6:],title=title,file=k[6:]+'.txt'))
  body=dict(schema=c.SCHEMA,nonce=nonce,stage=c.STAGE,pid=pid,keys=list(c.KEYS),recordsSHA256=[c.sha(records[k]) for k in c.KEYS],originalSHA256=c.sha(c.RAW[0]),changedSHA256=c.sha(c.CHANGED),bytes=len(c.RAW[0]))
  raw=json.dumps(body).encode();self.assertEqual(c.request(raw,nonce,pid,catalog,originals,records),body)
  for name,value in [('nonce',str(uuid.uuid4()).upper()),('pid',124),('keys',list(reversed(c.KEYS))),('bytes',True),('changedSHA256','a'*64),('recordsSHA256',['a'*64]*3),('stage','different')]:
   with self.subTest(name=name),self.assertRaises(ValueError):c.request(json.dumps({**body,name:value}).encode(),nonce,pid,catalog,originals,records)
  for variant in [catalog+[catalog[0]],list(reversed(catalog)),[{**catalog[0],'file':'../outside.txt'},*catalog[1:]]]:
   with self.assertRaises(ValueError):c.request(raw,nonce,pid,variant,originals,records)
  with self.assertRaises(ValueError):c.request(raw,nonce,pid,catalog,{**originals,c.KEYS[0]:c.CHANGED},records)
  bad=json.loads(records[c.KEYS[1]]);bad['extracts'][1].pop('dwellRevision')
  with self.assertRaises(ValueError):c.request(raw,nonce,pid,catalog,originals,{**records,c.KEYS[1]:json.dumps(bad).encode()})
  with self.assertRaises(ValueError):c.request(raw[:-1]+b',"pid":123}',nonce,pid,catalog,originals,records)
if __name__=='__main__':unittest.main()
