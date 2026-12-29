"""Prepare exact standalone D03 helper and existing-contract assertions, no compile."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
FIXTURE="D03CompactCollisionChecks.swift"
EXPECTED_HELPER="da1d78df1d853b82274a1fc97f2a0660a570cf16"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def blob(b):
    if isinstance(b,str):b=b.encode('utf-8')
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def pinned(path,h):
    need(path.is_file() and path.resolve()==path and path.stat().st_nlink==1,'regular pinned input '+str(path))
    b=path.read_bytes();need(blob(b)==h,'exact blob '+str(path));return b
def apply(s,rows,reverse=False):
    for a,b in ([(b,a) for a,b in reversed(rows)] if reverse else rows):
        need(s.count(a)==1,'exact anchor '+a[:70]);s=s.replace(a,b,1)
    return s
def prepare(root,out):
    r=json.loads(pinned(HERE/'recipe.json','2d1f4207c7b8bdf2e83917e823c3a92907781654'))
    q=json.loads(pinned(HERE/'selected.json','740d8acf0849130be8ce33dd1c5f1f7d2606ce2f'))
    test=pinned(HERE/FIXTURE,'2c2aad745175344434b9ebde70a9d1f0d7c962eb')
    cat=pinned(root/'DuoReader/LibraryCatalog.swift',r['pins']['DuoReader/LibraryCatalog.swift']).decode('utf-8')
    store=pinned(root/'DuoReader/CollectionStore.swift',r['pins']['DuoReader/CollectionStore.swift']).decode('utf-8')
    need(all(store.count(t)==1 and ('"'+t+'"').encode() in test for t in r['titles']),'exact existing twin names')
    old=pinned(root/r['path'],r['pre']).decode('utf-8');s=old
    manifest=json.loads(pinned(root/q['manifestPath'],q['manifest']))
    ops=manifest['plans'][r['path']]['ops'];need(len(ops)==len(q['chain'])==5,'exact selected chain')
    for op,c in zip(ops,q['chain']):
        need(op['recipe']==c['path'] and manifest['pins'][c['path']]==c['pin'] and blob(s)==c['before'] and op['sha']==c['after'],'exact selected recipe')
        d=json.loads(pinned(root/c['path'],c['pin']))
        for key in op['ptr']:d=d[key]
        edits=[[x['before'],x['after']] for x in d]
        need(len(edits)==c['count'],'exact edit count')
        post=apply(s,edits);need(blob(post)==c['after'] and apply(post,edits,True)==s,'exact selected inverse');s=post
    compact=apply(s,r['replacements'])
    need(blob(s)==q['selected'] and blob(compact)==q['post'] and apply(compact,r['replacements'],True)==s,'exact selected compact inverse')
    # Projection is only the actual enum declaration/cases/code property;
    # no stub of its unrelated LibraryText-dependent methods is compiled.
    start='enum LibrarySection: Int, CaseIterable {'
    end='\n    var name:'
    need(cat.count(start)==1 and cat.count(end)==1,'actual enum projection anchors')
    i=cat.index(start);j=cat.index(end,i)
    project=cat[i:j]+'\n}'
    type_anchor='enum CategoryStrip {'
    method='    static func distinguishingDetail('
    endpoint='\n    }\n}'
    need(compact.count(type_anchor)==1 and compact.count(method)==1,'exact helper anchors')
    i=compact.index(method,compact.index(type_anchor));j=compact.index(endpoint,i)
    helper=compact[i:j+6]
    # One exact Foundation source contains the original code property and
    # exact production helper body; no duplicate logic or coordinate model.
    source='import Foundation\n\n'+project+'\n\n'+type_anchor+'\n'+helper+'\n}\n'
    need(blob(source)==EXPECTED_HELPER,'exact projected source')
    need(not out.exists() and out.parent.is_dir() and not out.is_relative_to(root) and not out.is_relative_to(HERE),'fresh disjoint output')
    out.mkdir()
    (out/'D03CompactCollisionHelper.swift').write_bytes(source.encode('utf-8'))
    (out/FIXTURE).write_bytes(test)
    print(json.dumps({'sourceOnly':True,'selected':q['selected'],'compact':q['post'],'helper':EXPECTED_HELPER,'fixture':blob(test),'expectedChecks':21,'compiled':False,'executed':False}))
if __name__=='__main__':prepare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
