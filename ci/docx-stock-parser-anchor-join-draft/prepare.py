"""Prepare exact public synthetic DOCX parser/semantic-anchor inputs, never user data."""
import base64, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path

CURRENT='646f68dabcd2cfb094f78b52468d680e7b3e5a2c'
OLD='4aa692301e70d4169c569963324a4852dd2e34fd'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
PINS={
    'DuoReader/ImportedBook.swift':'e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d',
    'ci/docx-sdk273/Harbor.b64':'4b557d92ac51e9cbb0da77b9a5b22d72c97171e2',
    'ci/docx-nonzero-anchor-draft/fixture.py':'6774833389b362118d55fff7b21edcf77300f256',
    'ci/docx-unique-sentence-review-draft/fixture_review.py':'d2001ba26e991d10d5b8454d6c74da4d32a1eb99',
    'ci/docx-stock-parser-witness-draft/prepare_control.py':'9a7623cd8d2393aa40781c69f7ed2bd7639fcb74',
    'ci/docx-same-paragraph-anchor-draft/SentenceAnchor.swift':'097140e77f29583f7bd86ca62489f448beddae59',
}
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(repo, ref, p):
    spec=ref+':'+p
    def git(*a):return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*a])
    assert git('rev-parse',spec).decode().strip()==PINS[p]
    b=git('show',spec)
    assert obj(b)==PINS[p]
    return b
def module(name,b):
    m=importlib.util.module_from_spec(importlib.util.spec_from_loader(name,loader=None))
    exec(compile(b,'<pinned synthetic fixture>','exec'),m.__dict__)
    return m
def frame(rows):
    out=len(rows).to_bytes(8,'big')
    for row in rows:
        b=row.encode('utf-8')
        out+=len(b).to_bytes(8,'big')+b
    return out
def locate(row,text):
    b=row.encode(); n=text.encode()
    assert b.count(n)==1
    i=b.index(n)
    return [i,i+len(n)]
def main(repo,out):
    data={p:read(repo,CURRENT,p) for p in PINS}
    for p in ('ci/docx-sdk273/Harbor.b64','ci/docx-nonzero-anchor-draft/fixture.py'):
        assert read(repo,OLD,p)==data[p]
    assert read(repo,FORMAL,'DuoReader/ImportedBook.swift')==data['DuoReader/ImportedBook.swift']
    raw=base64.b64decode(b''.join(data['ci/docx-sdk273/Harbor.b64'].splitlines()),validate=True)
    assert sha(raw)=='8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2'
    native=module('native_builder',data['ci/docx-unique-sentence-review-draft/fixture_review.py'])
    historic=module('historic_builder',data['ci/docx-nonzero-anchor-draft/fixture.py'])
    control=module('control_builder',data['ci/docx-stock-parser-witness-draft/prepare_control.py'])
    a=native.build(raw); assert a==native.build(raw) and sha(a)=='19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486'
    rows=list(native.EXPECTED); row=rows[10]
    ss=[s+'。' for s in row.split('。')[:-1]]
    assert len(ss)==len(set(ss))==11
    base,b,m=control.build(repo); base2,b2,m2=control.build(repo)
    assert base==base2==historic.build(raw) and b==b2 and m==m2
    unicodeRows=list(historic.EXPECTED); unicodeRows[10]=m['text']
    assert m['a']==[0,1178] and m['b']==[1179,2604]
    out.mkdir(exist_ok=False)
    def save(p,data):
        with (out/p).open('xb') as f:f.write(data)
    def entry(name, archive, rr, x,y):
        assert len(rr)==29
        framed=frame(rr); digest=sha(archive)
        save(name+'.docx',archive); save(name+'.frame',framed)
        return dict(name=name,archiveDigest=digest,revision=sha(framed),a=x,b=y)
    manifest={'row':10,'fixtures':[entry('HarborAnchorSentence',a,rows,locate(row,ss[3]),locate(row,ss[6])),entry('HarborAnchorLongControl',b,unicodeRows,m['a'],m['b'])]}
    assert manifest['fixtures'][0]['archiveDigest']!=manifest['fixtures'][1]['archiveDigest']
    save('contract.json',json.dumps(manifest,sort_keys=True).encode())
    save('ImportedBook.swift',data['DuoReader/ImportedBook.swift'])
    save('SentenceAnchor.swift',data['ci/docx-same-paragraph-anchor-draft/SentenceAnchor.swift'])
    print('DOCX STOCK PARSER ANCHOR INPUTS VERIFIED')
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
