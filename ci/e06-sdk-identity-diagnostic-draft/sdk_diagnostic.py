"""Read-only exact Apple SDK identity diagnostic; no compilation or fixture."""
import hashlib, os, platform, sys, time, types
from pathlib import Path

SDK_GATE='ci/f02-f03-host-execution-v2-draft/invoke.py'
SDK_SHA='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
OWNER='ci/docx-xctest-searchpath-outer-draft/execute.py'
OWNER_SHA='3c39529d656b4371febf619211584f561c616c6327559e4cd4387b17dc16b6bf'
RETAINED='ci/e06-e01-retained-host-draft/run.py'
RETAINED_SHA='bcd484e74a8f7ce879b507f8494ad13d284944b037d21ba90a9db37f4a4ab452'

def require(ok):
    if not ok: raise ValueError('fixed SDK diagnostic guard')

def pinned(root, path, digest):
    p=root/path
    require(p.resolve()==p and p.is_file() and p.stat().st_nlink==1)
    raw=p.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==digest)
    m=types.ModuleType(p.stem)
    m.__file__=str(p)
    exec(compile(raw,m.__file__,'exec'),m.__dict__)
    return m

def classify(v,sdk,developer,*,path_type=Path):
    developer_ok=v.developer_valid(developer)
    literal_ok=v.sdk_valid(sdk,developer)
    result={'developer':developer_ok,'literal':literal_ok,'directory':None,'canonical':'NOT_INSPECTED','old_gate':False}
    # Never resolve arbitrary reported paths; only the exact selected SDK.
    if not developer_ok or not literal_ok: return result
    p=path_type(sdk)
    try:
        resolved=p.resolve()
        result['directory']=p.is_dir()
    except (OSError,RuntimeError,ValueError):
        result['canonical']='EXCEPTION'
        return result
    if resolved==p: result['canonical']='EXPECTED_VERSIONED'
    elif resolved==p.with_name('MacOSX.sdk'): result['canonical']='UNVERSIONED_SIBLING'
    elif resolved.parent==p.parent: result['canonical']='OTHER_SDK_SIBLING'
    else: result['canonical']='OUTSIDE_EXPECTED_SDK_DIRECTORY'
    result['old_gate']=bool(result['directory'] and resolved==p)
    return result

def report(result):
    for name in ('developer','literal','directory','old_gate'):
        value=result[name]
        require(value is None or type(value) is bool)
        print('SDK_IDENTITY '+name.upper()+' '+('UNAVAILABLE' if value is None else 'TRUE' if value else 'FALSE'),flush=True)
    require(result['canonical'] in {'NOT_INSPECTED','EXCEPTION','EXPECTED_VERSIONED','UNVERSIONED_SIBLING','OTHER_SDK_SIBLING','OUTSIDE_EXPECTED_SDK_DIRECTORY'})
    print('SDK_IDENTITY CANONICAL '+result['canonical'],flush=True)

def probe(root,start):
    # Outer must separately verify exact tracked files and activation identity.
    require(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and not os.environ.get('RUNNER_DEBUG'))
    v=pinned(root,SDK_GATE,SDK_SHA)
    owner=pinned(root,OWNER,OWNER_SHA)
    retained=pinned(root,RETAINED,RETAINED_SHA)
    os.environ['DEVELOPER_DIR']=v.DEVELOPER
    rows=[
        ('XCODE',['xcodebuild','-version']),
        ('SDK_PATH',['xcrun','--sdk','macosx','--show-sdk-path']),
        ('SDK_VERSION',['xcrun','--sdk','macosx','--show-sdk-version']),
        ('SWIFT',['xcrun','--sdk','macosx','swiftc','--version']),
        ('DEVELOPER',[sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER]),
    ]
    values={}
    for i,(name,args) in enumerate(rows):
        now=time.monotonic()
        require(0<start<=now and start+240-now>=35*(len(rows)-i)+30)
        out,_=retained.bounded(args,30,owner.stop_direct,cwd=root)
        values[name]=out.decode('utf8','strict').strip()
        print('SDK_IDENTITY '+name+' COMMAND_OK',flush=True)
        if name=='XCODE': require(values[name]==v.XCODE)
        if name=='SDK_VERSION': require(values[name]==v.SDK_VERSION)
        if name=='SWIFT': require(v.swift_valid(values[name]))
    result=classify(v,values['SDK_PATH'],values['DEVELOPER'])
    report(result)
    require(result['old_gate'])
    print('SDK_IDENTITY ORIGINAL_GATE_OK',flush=True)

if __name__=='__main__':
    try:
        require(len(sys.argv)==2)
        probe(Path.cwd().resolve(),float(sys.argv[1]))
    except Exception:
        print('SDK_IDENTITY BLOCKED',flush=True)
        raise SystemExit(2)
