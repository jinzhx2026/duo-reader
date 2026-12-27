"""No registration: render exact local-only target from a separate inert commit."""
import argparse,hashlib,re,subprocess
from pathlib import Path
H='553a5727125d49042f46c05db4e5b9f07ea7f66c'
SOURCE='9da4506983b6dd827f38211b2aeff0db25d9435e'
S='9c06a93bcc42398bba14f0afcd8efb19357aaaf810ebe9ab19c52823c2f81853'
BASE='bfa829f24bc437480b6597a95c134a47d8d6aded'
F='1cede001a6f0767e31b81f4980e47b206ff31c60'
D='ci/docx-stock-parser-swiftpm-draft'
OLD='duo-docx-stock-parser-linux-v1'
NEW='duo-docx-stock-parser-swiftpm-linux-v1'
OM=f'Test exact stock DOCX parser on Linux [{OLD}]'
NM=f'Build exact stock DOCX parser with local SwiftPM [{NEW}]'
def need(x):
    if not x: raise ValueError('unreviewed SwiftPM scope')
def git(repo,*a):return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60).decode()
def once(s,a,b,n=1):
    need(s.count(a)==n);return s.replace(a,b)
def render(repo,p):
    need(re.fullmatch(r'[0-9a-f]{40}',p) and git(repo,'rev-parse','HEAD').strip()==p)
    need(git(repo,'show','-s','--format=%P',p).strip()==H)
    files=['Package.swift','README.md','manifest_gate.py','render.py','swiftpm.body']
    need(git(repo,'diff','--no-renames','--name-status',H,p).splitlines()==[f'A\t{D}/{x}' for x in sorted(files)])
    n=int(git(repo,'rev-list','--count',f'{F}..{p}'))
    need(512<=n<1023 and git(repo,'rev-parse',f'{p}~{n}').strip()==F)
    raw=git(repo,'show',f'{SOURCE}:.github/workflows/{OLD}.yml')
    need(hashlib.sha256(raw.encode()).hexdigest()==S)
    raw=once(raw,'name: Exact stock DOCX parser pure Swift Linux','name: Exact stock DOCX parser local SwiftPM Linux')
    raw=once(raw,OM,NM,2)
    raw=once(raw,OLD+'.yml',NEW+'.yml',2)
    raw=once(raw,BASE,p,2)
    raw=once(raw,'HEAD~632',f'HEAD~{n+1}')
    i=raw.index('          phase=DEPENDENCY\n');j=raw.index('          phase=ZIP_BUILD\n',i)
    dep=raw[i:j].replace('$tmp/zip','$tmp/ZIPFoundation')
    body=git(repo,'show',f'{p}:{D}/swiftpm.body')
    hashes=[]
    for name in ('Package.swift','manifest_gate.py'):
        s=git(repo,'show',f'{p}:{D}/{name}')
        need((repo/D/name).read_text()==s)
        h=hashlib.sha256(s.encode()).hexdigest()
        hashes.append(f"printf '{h}  %s\\n' \"$newsrc/{name}\" | sha256sum -c -")
    body=once(body,': "__NEW_SOURCE_HASHES__"','\n'.join(hashes))
    return raw[:i]+dep+''.join('          '+line+'\n' for line in body.splitlines())
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--repo',required=True,type=Path);a.add_argument('--parent',required=True);a.add_argument('--out',required=True,type=Path);v=a.parse_args()
    raw=render(v.repo,v.parent)
    with v.out.open('x') as f:f.write(raw)
