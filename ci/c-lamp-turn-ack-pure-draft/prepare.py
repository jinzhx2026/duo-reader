"""Prepare actual current cross-caller lamp-ack helper fixture. No compiler/runtime."""
import hashlib,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PINS={
    "DuoReader/ReadingLamp.swift":"015de513341eae3f961145cc8839bcb8fd7eee27",
    "DuoReader/LampText.swift":"d21dc5115718a258a48e4c1dd0042a0b2a1669ea",
    "DuoReader/ReaderScreen.swift":"407216f2160bffe7c68f966f095d2d1c977b1992",
    "DuoReader/PersonalShelf.swift":"ad378abbd5e015fba5a144a9e52a29a7a9bcb516",
    "ci/c-audio-intent-joint-draft/recipe.json":"ea3792e31c63f671125352409f5394d8b7fd3e83",
    "ci/audio-session-intent-draft/listening-intent.patch":"ad3a3857e2396d28f564d110f4a5c4eef16a7947",
    "ci/audio-terminal-exact-inert/ReadingLamp.swift.patch":"c19ad6abe5f4fe5835829da9a5f51abc8bfc4ea1",
    "ci/c-completed-settings-draft/completed-settings.patch":"91cc31ead5c35112ff148bce2fb0d171fc860fe0",
    "ci/lamp-turn-ack-draft/recipe.json":"7ec316b37982135f1afb3131fc3ec71203f09221",
    "ci/e01-final-available-dependency-draft/manifest.json":"105db0468f8abc57fbdf2b27a6072df788eeec96",
    "ci/e07-audio-typed-delta-draft/manifest.json":"179d8a2f2d4cc80d60ce7a66d3747f5b6707b65b",
    "ci/a06-auto-flow-points-draft/recipe.json":"302ba027d223c9798f286d6ac51a3f249c8f0324",
    "ci/owned-text-writer-wrapper-draft/recipe.json":"40dd7e7be966f562e136f4f21778129b120b0a81",
    "ci/owned-reader-note-typed-draft/recipe.json":"ec698d56f6ab064eff8a4d0a4081955183247297",
    "ci/owned-text-historical-preview-draft/recipe.json":"91ea496af0ae41c422b591e5292b6bd9734db03b"
}
EXPECTED={"DuoReader/ReadingLamp.swift":"9c3f044333434dd647f27b7ae46ac9ca00d81b6e",
          "DuoReader/ReaderScreen.swift":"12139f4fb18d683a066e87b60b0578c164f815fb",
          "DuoReader/PersonalShelf.swift":"65e168f509e26b180ebef6653d0bc78685ad0e16"}
def need(x,msg):
    if not x:raise ValueError(msg)
def blob(raw):
    if isinstance(raw,str):raw=raw.encode('utf-8')
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def pinned(p,h):
    need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,'regular pinned file '+str(p))
    raw=p.read_bytes();need(blob(raw)==h,'exact blob '+str(p));return raw.decode('utf-8')
def hunks(p):
    out=[]
    for h in re.split(r"^@@ [^\n]+\n",p,flags=re.M)[1:]:
        lines=[l for l in h.split("\n") if l and l[0] in " +-"]
        out.append({"before":"".join(l[1:]+"\n" for l in lines if l[0]!="+"),"after":"".join(l[1:]+"\n" for l in lines if l[0]!="-")})
    return out
def app(s,edits,reverse=False):
    for e in reversed(edits) if reverse else edits:
        a,b=e['before'],e['after']
        if reverse:a,b=b,a
        need(a and s.count(a)==1,'exact anchor '+a[:80]);s=s.replace(a,b,1)
    return s
def unique(s,a,b):
    need(s.count(a)==1,'exact rebind '+a);return s.replace(a,b,1)
def prepare(root,out):
    raw={n:pinned(root/n,h) for n,h in PINS.items()}
    jr=json.loads(raw['ci/c-audio-intent-joint-draft/recipe.json'])
    ack=json.loads(raw['ci/lamp-turn-ack-draft/recipe.json'])
    m=json.loads(raw['ci/e01-final-available-dependency-draft/manifest.json'])
    e=json.loads(raw['ci/e07-audio-typed-delta-draft/manifest.json'])
    need(all(e['postHashes'][n]==h for n,h in EXPECTED.items()),'exact selected typed outputs')
    ip=raw['ci/audio-session-intent-draft/listening-intent.patch']
    def section(n):
        marker='diff --git a/'+n+' b/'+n+'\n'
        need(ip.count(marker)==1,'exact patch path '+n)
        return hunks(ip.split(marker)[1].split('diff --git')[0])
    lamp='DuoReader/ReadingLamp.swift';stock=raw[lamp]
    tt=hunks(raw['ci/audio-terminal-exact-inert/ReadingLamp.swift.patch'])
    cc=hunks(raw['ci/c-completed-settings-draft/completed-settings.patch'])
    ii=section(lamp);need((len(tt),len(cc),len(ii))==(2,2,17),'exact patch counts')
    joint=app(app(stock,tt),cc)
    need(blob(joint)==jr['expectedJoint']=='b11ba06af2889f77d7fbf615f51b77cbd6731497' and app(app(joint,cc,True),tt,True)==stock,'owner joint exact and inverse')
    rb=jr['rebind'];i=rb['intentIndex']
    need([j for j,x in enumerate(ii) if joint.count(x['before'])!=1]==[i],'sole old conflict')
    ri=[dict(x) for x in ii]
    ri[i]['before']=unique(ri[i]['before'],rb['old'],rb['completed'])
    ri[i]['after']=unique(ri[i]['after'],rb['intent'],rb['combined'])
    combined=app(app(joint,ri),[jr['extension']])
    need(blob(combined)==jr['expectedLamp']=='73157c0e906336c98ceabc76f2c8c0c4128aeb55' and app(app(combined,[jr['extension']],True),ri,True)==joint,'exact combined inverse')
    # Reconstruct actual typed caller preimages from their selected plan.
    pre={lamp:combined}
    for n in ('DuoReader/ReaderScreen.swift','DuoReader/PersonalShelf.swift'):
        s=raw[n]
        for op in m['plans'][n]['ops']:
            rp=op['recipe'];need(m['pins'][rp]==PINS[rp],'selected recipe pin')
            d=json.loads(raw[rp])
            for k in op['ptr']:d=d[k]
            rows=[dict(before=x[0],after=x[1]) if isinstance(x,list) else x for x in d]
            after=app(s,rows);need(blob(after)==op['sha'] and app(after,rows,True)==s,'actual selected caller stage')
            s=after
        pre[n]=s
    post={}
    for f in ack['files']:
        n=f['path'];s=pre[n]
        need(blob(s)==f['input_sha'],'exact turn ack input')
        z=app(s,f['edits']);need(blob(z)==f['output_sha']==EXPECTED[n] and app(z,f['edits'],True)==s,'exact turn ack inverse')
        post[n]=z
    source=post[lamp];start='// The parent commits the actual source page before a pending turn is accepted.'
    end='struct ReadingLamp: View {'
    need(source.count(start)==1 and source.count(end)==1,'exact helper projection anchors')
    i=source.index(start);helper=source[i:source.index(end,i)]
    need(blob(helper)=='ba30eac2a62eebd09114b860223bd1e2f722b4c6','byte-exact new private helper')
    # The actual accepted and matching guards remain in the production view,
    # not in the pure fixture; no fabricated callback, storage or playback.
    need('guard let pending, pending.accepted, pending.matches(page: page, text: text), !text.lines.isEmpty else {' in source,'actual UI accepted+match gate')
    intent=section('DuoReader/ListeningIntent.swift')
    need(len(intent)==1 and not intent[0]['before'] and blob(intent[0]['after'])=='71019be6146a1bd23f02d13119ff19970200c2c1','exact real ListeningIntent')
    test=pinned(HERE/'LampTurnAckChecks.swift.in','3163fc5ba78da433cafc62bf09ec917a781a2b7f')
    whole='import Foundation\n\n'+helper+test
    need(blob(whole)=='8a61abbc91523afe1a474dac6fa03c6d6ba1068d','exact actual helper plus assertion source')
    need(not out.exists() and out.parent.is_dir() and not out.is_relative_to(root) and not root.is_relative_to(out) and not out.is_relative_to(HERE),'fresh disjoint output')
    out.mkdir(mode=0o700)
    paths={'LampText.swift':raw['DuoReader/LampText.swift'],'ListeningIntent.swift':intent[0]['after'],'LampTurnAckChecks.swift':whole}
    for n,s in paths.items():(out/n).write_bytes(s.encode('utf-8'))
    print(json.dumps({'sourceOnly':True,'currentTyped':EXPECTED,'fixturePaths':{n:blob(s) for n,s in paths.items()},'expectedChecks':25,'compiled':False,'executed':False}))
if __name__=='__main__':prepare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
