#!/usr/bin/env python3
"""Read-only pinned source replay; never emits or compiles app sources."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=json.loads((HERE/'recipe.json').read_bytes())
def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(s):
    b=s.encode('utf-8')
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def edits(s, es, inverse=False):
    for e in reversed(es) if inverse else es:
        a,b=(e['before'], e['after']) if isinstance(e,dict) else e
        if inverse: a,b=b,a
        need(a and s.count(a)==1,'anchor '+a[:70])
        s=s.replace(a,b,1)
    return s
def main(root):
    src={}
    for p,h in R['context_pins'].items():
        src[p]=(root/p).read_bytes().decode('utf-8','strict')
        need(sha(src[p])==h,p+' pin')
    get=lambda p:json.loads(src[p])
    m=get('ci/e01-integration-dependency-draft/manifest.json')
    out={}
    for path,last in [('DuoReader/CollectionStore.swift','ci/owned-text-historical-preview-draft/recipe.json'),('DuoReader/LibraryView.swift','ci/e01-direct-atlas-note-owner-draft/recipe.json')]:
        s=src[path]
        for o in m['plans'][path]['ops']:
            e=get(o['recipe'])
            for k in o['ptr']: e=e[k]
            if o.get('rebindText'):
                e=[{k:v.replace('        pdfOpenings.removeValue(forKey: key)\n','        pdfOpenings.removeValue(forKey: key)\n        textOpenings.removeValue(forKey: key)\n',1) for k,v in e[0].items()}]+e[1:]
            orig=s
            s=edits(s,e)
            need(sha(s)==o['sha'] and edits(s,e,True)==orig,'prior '+path)
        f=next(f for f in get(last)['files'] if f['path']==path)
        if path.endswith('CollectionStore.swift'):
            need(sha(s)==get(last)['fullComposition']['input_sha'],'full historical input')
        else: need(sha(s)==f['input_sha'],'prior successor input')
        t=edits(s,f['edits'])
        if path.endswith('CollectionStore.swift'): need(sha(t)==get(last)['fullComposition']['output_sha'],'full historical output')
        # Historical Store stage was independently composed on the full Store;
        # its final full input/output is pinned in this recipe.
        need(edits(t,f['edits'],True)==s,'prior successor inverse')
        out[path]=t
    path='DuoReader/ShelfView.swift'
    a=get('ci/a06-auto-flow-points-draft/recipe.json')['sources'][path]
    b=get('ci/b10-opening-session-quiet-draft/recipe.json')
    out[path]=edits(edits(src[path],a['replacements']),b['edits'])
    need(sha(out[path])==b['combined_a06_sha'],'prior quiet order')
    need(edits(edits(src[path],b['edits']),a['replacements'])==out[path],'prior quiet second order')
    out['DuoReader/DuoReaderApp.swift']=src['DuoReader/DuoReaderApp.swift']
    for f in R['files']:
        path=f['path'];s=out[path]
        need(sha(s)==f['input_sha'],'stage input '+path)
        t=edits(s,f['edits'])
        need(sha(t)==f['output_sha'] and edits(t,f['edits'],True)==s,'stage output/inverse '+path)
        out[path]=t
    for p,term in R['controls']: need(term in out[p],'missing '+term)
    for p,term in R['forbidden']: need(term not in out[p],'forbidden '+term)
    c=out['DuoReader/CollectionStore.swift']
    span=c[c.index('    func openingTextPreview('):c.index('    private func textPair(')]
    forbidden=['beginTextReading(','textOpenings[','importedRecordAuthority.begin','importedRecordAuthority.mutate','store.set(','UserDefaults.standard.set','TextProgressTicket(','endTextReading(','importedPDFWriting = true']
    for term in forbidden: need(term not in span,'preview side effect '+term)
    s=out['DuoReader/ShelfView.swift']
    neutral=s[s.index('    private func neutralCeremony('):s.index('    private func quietCeremony(')]
    for term in ['SpreadReader(','leaves(','record.notes','ReadingRibbon(','record.page']: need(term not in neutral,'neutral interior '+term)
    print(f"{len(src)} exact stock pins; predecessor and 4 final forward/inverse replays; {len(R['controls'])} source checks, 16 forbidden controls. Source only; no Swift/native.")
if __name__=='__main__':
    main(Path(sys.argv[1]))
