"""Exact archived synthetic DOCX unique-sentence guard; no native or output files."""
import argparse,base64,hashlib,io,re,subprocess as sp,types,zipfile
from pathlib import Path
OWNER='fdcfce22651d033c37e81aeffdec38ae648eaefe';OWNER_TREE='8ada212ad0599fd93f7d3569d211a02cfab7cb89'
BASE='4aa692301e70d4169c569963324a4852dd2e34fd';BASE_TREE='95c464d567cd9917415ed23f172c9fe2fd125be4'
SOURCE='ci/docx-unique-sentence-review-draft/fixture_review.py';SOURCE_SHA='4491ec35c90418242bc5dda74363df3b3e324ec2b127b91d67765b04bbdc8d8d'
INPUT='ci/docx-sdk273/Harbor.b64';INPUT_SHA='e97fbf04918b4420a8cdf3ccd932e82f0eea7097b977dbdb9d47ae4809efb6fc';BASE_SHA='8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2'
README='ci/docx-unique-sentence-review-draft/README.md';README_SHA='f6eedd2b823c77f9ab69ea2e0ec35d9d4d684b9c351c8cfa5a55b19fd403944f'
SIZE=837195;SHA='19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486'
def need(ok,why):
 if not ok:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=30,stderr=sp.DEVNULL)
def pin(repo,ref,source,path,digest):
 for r in (ref,source):
  row=git(repo,'ls-tree',r,'--',path).decode().strip()
  need(re.fullmatch(r'100644 blob [0-9a-f]{40}\t'+re.escape(path),row),'exact regular source')
 raw=git(repo,'show',source+':'+path)
 need(sha(raw)==digest and raw==git(repo,'show',ref+':'+path),'exact source bytes')
 return raw
def inputs(repo,ref):
 need(re.fullmatch('[0-9a-f]{40}',ref) and git(repo,'rev-parse',ref+'^{commit}').decode().strip()==ref,'exact target')
 for r,t in ((OWNER,OWNER_TREE),(BASE,BASE_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'immutable source tree');git(repo,'merge-base','--is-ancestor',r,ref)
 source=pin(repo,ref,OWNER,SOURCE,SOURCE_SHA);pin(repo,ref,OWNER,README,README_SHA)
 encoded=pin(repo,ref,BASE,INPUT,INPUT_SHA)
 raw=base64.b64decode(b''.join(encoded.split()),validate=True)
 need(sha(raw)==BASE_SHA,'exact decoded base')
 return source,raw
def module(source):
 m=types.ModuleType('exact_owner_fixture');exec(compile(source,SOURCE,'exec'),m.__dict__);return m
def output(raw):
 need(type(raw) is bytes and len(raw)==SIZE and sha(raw)==SHA,'exact output bytes')
 # The immutable ZIP must also read and CRC-check every member.
 with zipfile.ZipFile(io.BytesIO(raw)) as archive:need(archive.testzip() is None,'zip integrity')
def oracle(m):
 need(len(m.EXPECTED)==29 and len(m.ROWS)==18,'expected row shape')
 for j,row in enumerate(m.ROWS):
  sentences=tuple(s+'。' for s in row.split('。')[:-1])
  need(len(sentences)==len(set(sentences))==11 and len(sentences)-1-6==4,'unique sentences and following content')
  a,b=sentences[3],sentences[6]
  for target,wrong in ((a,b),(b,a)):
   need(m.first_is_same(j,target,target) is True,'exact synthetic sentence')
   for invalid in ((j,target,wrong),(j,target,target[:-2]),((j+1)%len(m.ROWS),target,target),(j,target,sentences[-1]),(j,sentences[-1],sentences[-1]),(j,target,''),(True,target,target),(-1,target,target),(j,None,target)):
    need(m.first_is_same(*invalid) is False,'negative synthetic sentence')
def verify(repo,ref):
 source,raw=inputs(repo,ref);m=module(source)
 first=m.build(raw);output(first);need(m.build(raw)==first,'deterministic output')
 oracle(m)
 return dict(name=m.NAME,bytes=SIZE,sha256=SHA,rows=29,targets=36)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--ref',default=OWNER);a=p.parse_args()
 print(verify(a.repo,a.ref))
