"""Prepare only two public synthetic DOCX originals, no user/source download."""
import base64,hashlib,importlib.util,subprocess,sys
from pathlib import Path
REF='60dfe98c177fb9ac88e89df405a071d82bfcda37'
PINS={
 'ci/docx-sdk273/Harbor.b64':'4b557d92ac51e9cbb0da77b9a5b22d72c97171e2',
 'ci/docx-unique-sentence-review-draft/fixture_review.py':'d2001ba26e991d10d5b8454d6c74da4d32a1eb99',
 'DuoReader/CollectionStore.swift':'523db497f38d35e92b6376ee8553f51204928efb',
 'DuoReader/PersonalShelf.swift':'ad378abbd5e015fba5a144a9e52a29a7a9bcb516',
 'DuoReader/ImportedBook.swift':'e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d'
}
def sha(b):return hashlib.sha256(b).hexdigest()
def main(repo,out):
    def git(*a):return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=15)
    assert git('rev-parse',REF+'^{commit}').strip().decode()==REF
    assert git('rev-parse',REF+'^{tree}').strip().decode()=='ef829abd2d26d2f0dd561c1d75005484c2db2699'
    data={}
    for p,h in PINS.items():
        spec=REF+':'+p
        assert git('rev-parse',spec).strip().decode()==h
        b=git('show',spec)
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h
        data[p]=b
    assert b'var storageKey: String { "owned." + id }' in data['DuoReader/CollectionStore.swift']
    assert 'DOCX 自适应阅读 · 原版暂不可用'.encode() in data['DuoReader/PersonalShelf.swift']
    assert b'if ext == "doc" { throw Failure.invalid }' in data['DuoReader/ImportedBook.swift']
    a=base64.b64decode(b''.join(data['ci/docx-sdk273/Harbor.b64'].splitlines()),validate=True)
    mod=importlib.util.module_from_spec(importlib.util.spec_from_loader('exact_fixture',loader=None))
    exec(compile(data['ci/docx-unique-sentence-review-draft/fixture_review.py'],'<exact synthetic fixture>','exec'),mod.__dict__)
    b=mod.build(a)
    assert b==mod.build(a) and a!=b
    assert sha(a)=='8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2'
    assert sha(b)=='19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486'
    out.mkdir(exist_ok=False)
    for raw in (a,b):
        with (out/(sha(raw)+'.docx')).open('xb') as f:f.write(raw)
    print('DOCX PRIVATE PREVIEW INPUTS VERIFIED')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
