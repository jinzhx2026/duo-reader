"""Fork one previous exact activation in scratch; not active by itself."""
import argparse,hashlib,re,subprocess
from pathlib import Path
ORIGINAL='9da4506983b6dd827f38211b2aeff0db25d9435e'
BASE_TOP='ed7d73199417804538a4eb09fe683903a021f79d'
INERT='6b8d9d5846e7c6170348f5402d4d69fa9f81eceb'
SAFE_WRAP='1dd4200c39323aa9f7e8d166873b8a04bbb3230b0a8830f8ea02b83e940baa46'
SAFE_TESTS='98e9472199f775a3f353ccd9e6afa9e0db8b4930c53ea6e76d784e97fdc18d2f'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
EARLIER_FREEZE='bfa829f24bc437480b6597a95c134a47d8d6aded'
ORIGINAL_SHA='9c06a93bcc42398bba14f0afcd8efb19357aaaf810ebe9ab19c52823c2f81853'
OLD='duo-docx-stock-parser-linux-v1'
NEW='duo-docx-stock-parser-linux-zip-diagnostic-v1'
DIR='ci/docx-stock-parser-zip-diagnostic-draft'
PATH='.github/workflows/'+NEW+'.yml'
OLD_MESSAGE=f'Test exact stock DOCX parser on Linux [{OLD}]'
NEW_MESSAGE=f'Diagnose exact pinned ZIPFoundation compiler on Linux [{NEW}]'
def need(x):
    if not x: raise ValueError('diagnostic freeze/activation scope mismatch')
def once(raw,old,new,n=1):
    need(raw.count(old)==n);return raw.replace(old,new)
def git(repo,*args):return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=60).decode()
def render(repo,parent):
    need(re.fullmatch(r'[0-9a-f]{40}',parent) and git(repo,'rev-parse','HEAD').strip()==parent)
    names=sorted(['README.md','render_diagnostic.py','test_zip_fail_diagnostic.py','zip_fail_diagnostic.py'])
    need(git(repo,'show','-s','--format=%P',parent).strip()==INERT)
    need(git(repo,'show','-s','--format=%P',INERT).strip()==BASE_TOP)
    for before,after,mode in ((BASE_TOP,INERT,'A'),(INERT,parent,'M')):
        changes=git(repo,'diff','--no-renames','--name-status',before,after).splitlines()
        need(changes==[f'{mode}\t{DIR}/{n}' for n in names])
    distance=int(git(repo,'rev-list','--count',f'{FORMAL}..{parent}'))
    need(512<=distance<1023 and git(repo,'rev-parse',f'{parent}~{distance}').strip()==FORMAL)
    raw=git(repo,'show',f'{ORIGINAL}:.github/workflows/{OLD}.yml')
    need(hashlib.sha256(raw.encode()).hexdigest()==ORIGINAL_SHA)
    shim=git(repo,'show',f'{parent}:{DIR}/zip_fail_diagnostic.py')
    digest=hashlib.sha256(shim.encode()).hexdigest()
    need(digest==SAFE_WRAP and (repo/DIR/'zip_fail_diagnostic.py').read_text()==shim)
    tests=git(repo,'show',f'{parent}:{DIR}/test_zip_fail_diagnostic.py')
    need(hashlib.sha256(tests.encode()).hexdigest()==SAFE_TESTS and (repo/DIR/'test_zip_fail_diagnostic.py').read_text()==tests)
    raw=once(raw,'name: Exact stock DOCX parser pure Swift Linux','name: Exact stock DOCX pinned ZIP build diagnostic')
    raw=once(raw,OLD_MESSAGE,NEW_MESSAGE,2)
    raw=once(raw,OLD+'.yml',NEW+'.yml',2)
    raw=once(raw,EARLIER_FREEZE,parent,2)
    raw=once(raw,'HEAD~632',f'HEAD~{distance+1}')
    i=raw.index('          phase=ZIP_BUILD\n')
    j=raw.index('          phase=PARSER_BUILD\n',i)
    region=raw[i:j].splitlines()
    need(len(region)==4 and region[0].strip()=='phase=ZIP_BUILD' and
         region[1].startswith('          "$sw" -swift-version 5 ') and
         region[2].strip()=='test -s "$tmp/libZIPFoundation.so"')
    compile_line=region[1].strip()
    after=region[3].strip()
    categories=('CAP_LIMIT|DRIVER_EXIT_(C_HEADER|DRIVER_OPTION|FRONTEND_CRASH|FRONTEND_SIGNAL|GNU_COOKIE|MODULE_IMPORT|MULTIPLE|NATIVE_LINK|SWIFT_TYPECHECK|UNKNOWN)'
                '|DRIVER_START_FAILED|MODULE_(EMPTY|INVALID|MISSING)|OUTPUTS_PRESENT|SIGNAL|SO_(EMPTY|INVALID|MISSING)')
    block=[
        'phase=ZIP_BUILD',
        f'shim={DIR}/zip_fail_diagnostic.py',
        f'printf \'{digest}  %s\\n\' "$shim" | sha256sum -c -',
        'marker="$(python3 -I -B "$shim" "$tmp/libZIPFoundation.so" "$tmp/modules/ZIPFoundation.swiftmodule" -- '+compile_line+' 3>&-)"',
        "grep -Exq 'DOCX STOCK PARSER ZIP DIAGNOSTIC ("+categories+")' <<< \"$marker\"",
        '[[ "$marker" != *$\'\\n\'* ]]',
        'printf \'%s\\n\' "$marker" >&3',
        'test "$marker" = \'DOCX STOCK PARSER ZIP DIAGNOSTIC OUTPUTS_PRESENT\'',
        'test -s "$tmp/libZIPFoundation.so"',
        'test -s "$tmp/modules/ZIPFoundation.swiftmodule"',
        after,
    ]
    return raw[:i]+''.join('          '+line+'\n' for line in block)+raw[j:]
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--parent',required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();raw=render(a.repo,a.parent)
    with a.out.open('x') as f:f.write(raw)
