"""Exact dormant passive callback overlay on prior real diagnostic; no formal source edit."""
import hashlib,json,os,subprocess as sp,sys
from pathlib import Path
BASE='ci/f04-real-late-endpoint-draft'
FREEZE='80bc0fcee5d9c200f55d36e2ba25d592d1a86833';TREE='2b77e847b09e4674c46e6a137f1bc2e50cccdaff'
HOST='506febca8653f8f37acae94d6dfea663066b4d1c';HOST_TREE='b768df7329fc79da35e74a7952e2a6ba9ad84fe2'
HERE=Path(__file__).resolve().parent
BASE_FILES='07b527560dcec7063b6b62929f82dbee1e6b8e054288bbc41d0ec490d3e93d76'
POST_MAP='406c1430b6b594c105918387cfd1b40efe031a895150238639239fdaf1df0c2c'
SHELF='product/DuoReader/PersonalShelf.swift';ROUTE='product/DuoReaderUITests/F04LateEndpointTests.swift'
POST={SHELF:'d697323b3427865ac2a13d87e3ffd2a240a5e0b40f6e1024f6dfb08e60e78bed',ROUTE:'732027923a978b35dfb238c38a9fdd6ff8aac5b529ec4cc733f6167436165c4d','donors/A/Courier.swift':'7531da5b4954babd3a2bbf443a8ff2fd35352ebc49532af743bc1a391b2e8ab6','donors/B/Courier.swift':'ab0b1400b81058281af96e71382c319e2bd0ce567cc6f2dc855839e4a598d994','donors/C/Courier.swift':'fa5bfff5c927b5893b469289493b3a42b73eef4d0d5235281f93a4d69489b782'}
PRE={SHELF:'088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059',ROUTE:'fc459736f3dd64166766835ce378e834de71f8a6c71063b43229e7c69fbf6422',
'donors/A/Courier.swift':'0d8cd34a7e0840b748e94f8aae1f3160355c8d307d8c2a47c303956f89c66a21','donors/B/Courier.swift':'858b9991b6fbc9ec8aed9ee97d0cb23fcd2fc54ad251f994a2a82399b50b2427','donors/C/Courier.swift':'6623e59670693c1aed12c04487b58fd154fa2c0aedf9a6a55a1812ab54afc8b5'}
ROWS=(('A','F04Fruit','苹果是一种水果。\n'),('B','F04Company','苹果是一家科技公司。\n番茄又称西红柿。\n'),('C','F04Tomato','西红柿又称番茄。\n'))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
KEYS=tuple('owned.'+sha(r[2].encode()) for r in ROWS)
def once(s,a,b):
 need(s.count(a)==1,'exact callback anchor');return s.replace(a,b)
def trace():
 raw=(HERE/'Trace.swift.in').read_text();return once(raw,'@KEYS@',json.dumps(list(KEYS),ensure_ascii=False))
def render(rows):
 need(all(sha(rows[k])==h for k,h in PRE.items()),'exact private diagnostic preimages')
 out={};p=rows[SHELF].decode()
 # CryptoKit is already imported by this actual PersonalShelf source.
 need('import CryptoKit\n' in p,'actual hashing import')
 p=once(p,'            resolve(urls)','''#if DEBUG && targetEnvironment(simulator)
            if F04FilesTrace.token() != nil {
                let name = urls.count == 1 && urls[0].isFileURL ? urls[0].lastPathComponent : "invalid"
                F04FilesTrace.event("import", name, "-")
            }
#endif
            resolve(urls)''')
 old='''            source.capture(i, key: volume.storageKey, quote: excerpt, terms: terms, afterDwell: true, into: &reading)
            reading.save(key: volume.storageKey, store: .standard)'''
 new='''#if DEBUG && targetEnvironment(simulator)
            let f04WasVerified = reading.extracts?.contains(where: { $0.index == i && $0.dwellRevision == sourceRevisionForF04(volume.storageKey) }) == true
#endif
'''+old+'''
#if DEBUG && targetEnvironment(simulator)
            if F04FilesTrace.token() != nil && !f04WasVerified,
               let role = F04FilesTrace.keys.firstIndex(of: volume.storageKey),
               F04FilesTrace.quotes[role].indices.contains(i),
               F04FilesTrace.quotes[role][i] == excerpt,
               reading.extracts?.contains(where: {
                   $0.index == i && $0.text == excerpt &&
                   $0.capturedRevision == sourceRevisionForF04(volume.storageKey) &&
                   $0.dwellRevision == sourceRevisionForF04(volume.storageKey)
               }) == true,
               let bytes = UserDefaults.standard.data(forKey: volume.storageKey) {
                F04FilesTrace.event("dwell", F04FilesTrace.names[role],
                    String(volume.storageKey.dropFirst(6)), key: volume.storageKey,
                    paragraph: String(i), record: F04FilesTrace.digest(bytes))
            }
#endif'''
 out[SHELF]=(once(p,old,new)+'\n'+trace()+'''
#if DEBUG && targetEnvironment(simulator)
private func sourceRevisionForF04(_ key: String) -> String { "import-1:" + String(key.dropFirst(6)) }
#endif
''').encode()
 out[ROUTE]=once(rows[ROUTE].decode(),'            donor.launch()','            donor.launchEnvironment["F04_LATE_TOKEN"] = token\n            donor.launch()').encode()
 for role,title,_ in ROWS:
  path='donors/'+role+'/Courier.swift';s=rows[path].decode()
  s=once(s,'import UIKit\n','import UIKit\n#if DEBUG && targetEnvironment(simulator)\nimport CryptoKit\n#endif\n')
  a='                parent.finish(url.standardizedFileURL != source.standardizedFileURL ? "saved" : "not-exported")'
  s=once(s,a,'''#if DEBUG && targetEnvironment(simulator)
                if url.standardizedFileURL != source.standardizedFileURL {
                    F04FilesTrace.event("export", filename, F04FilesTrace.digest(payload))
                }
#endif
'''+a)
  a='            parent.finish((try? Data(contentsOf: url)) == payload ? "bytes-confirmed" : "mismatch")'
  s=once(s,a,'''            let actual = try? Data(contentsOf: url)
#if DEBUG && targetEnvironment(simulator)
            if let actual, actual == payload {
                F04FilesTrace.event("reopen", filename, F04FilesTrace.digest(actual))
            }
#endif
            parent.finish(actual == payload ? "bytes-confirmed" : "mismatch")''')
  out[path]=(s+'\n'+trace()).encode()
 return out
def apply(repo,root,report):
 # Explicitly require freshly prepared disjoint private diagnostic root. The
 # old renderer produced all source hashes, and independently verified map.
 repo,root=Path(repo).resolve(),Path(root).resolve()
 need(root.is_dir() and not root.is_relative_to(repo) and not repo.is_relative_to(root),'private disjoint prepared root')
 def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
 for ref,tree in ((FREEZE,TREE),(HOST,HOST_TREE)):
  need(git('rev-parse',ref+'^{tree}').decode().strip()==tree,'exact frozen source/host');git('merge-base','--is-ancestor',ref,'HEAD')
 need(report['diagnosticProductMap']=='f714f61e4896fb24991d173c8bdcf3023e8e41559a7496e35c6c300c0a1c4e4e' and len(report['files'])==138 and sha(json.dumps(report['files'],sort_keys=True,separators=(',',':')).encode())==BASE_FILES,'exact base diagnostic')
 actual={}
 for path,h in report['files'].items():
  p=root/path;need(p.is_relative_to(root) and p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'exact regular prepared leaf')
  raw=p.read_bytes();need(sha(raw)==h,'prepared bytes drift');actual[path]=raw
 need({str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}==set(actual),'exact prepared inventory')
 out=render(actual)
 result={**report['files'],**{p:sha(v) for p,v in out.items()}}
 product={p.removeprefix('product/'):h for p,h in result.items() if p.startswith('product/')}
 need(sha(json.dumps(product,sort_keys=True,separators=(',',':')).encode())==POST_MAP and {p:sha(v) for p,v in out.items()}==POST,'exact private callback postimage map')
 for path,raw in out.items(): (root/path).write_bytes(raw)
 return dict(schema='F04-REAL-FILES-CALLBACK-1',baseMap=report['diagnosticProductMap'],privateProductMap=POST_MAP,changed={p:sha(v) for p,v in out.items()},files=result,actualNativeTest=False)
