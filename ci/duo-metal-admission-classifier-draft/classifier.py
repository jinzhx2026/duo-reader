"""Pure fixed-marker diagnostic for the exact owner Metal admission route."""
from pathlib import Path
import hashlib,re,subprocess
ACT='c90d11ea9df44dcf1dffcd37a110ec27944e5f01'
WORKFLOW='.github/workflows/duo-p0-metal-simulator-compiler-admission-v2.yml'
WORKFLOW_SHA='5fb5da224d6be66f0931b6045d11c4527d6968d7032fe58f4454f4c492321263'
MAX_STREAM=65536
MISSING=b"error: error: cannot execute tool 'metal' due to missing Metal Toolchain; use: xcodebuild -downloadComponent MetalToolchain\n"
READY_PATTERN=rb'Apple (?:metal|LLVM) version [0-9][^\r\n]*'
def classify(returncode,stdout,stderr):
    if type(returncode) is not int or type(stdout) is not bytes or type(stderr) is not bytes:
        return 'invalid-result'
    if len(stdout)>MAX_STREAM or len(stderr)>MAX_STREAM:
        return 'stream-bound'
    if returncode!=0:
        if 1<=returncode<=255 and stdout==b'' and stderr==MISSING:
            return 'missing-exact'
        return 'nonzero-unknown'
    if any(re.fullmatch(READY_PATTERN,l.strip(),re.I)
           for l in b'\n'.join((stdout.strip(),stderr.strip())).splitlines()):
        return 'ready'
    return 'version-unrecognized'
def diagnose(call,args,ceiling):
    """Invokes the existing command exactly once; fixed category only."""
    try:p=call(args,ceiling)
    except subprocess.TimeoutExpired:return 'timeout'
    except TimeoutError:return 'deadline'
    except (OSError,ValueError):return 'execution-error'
    return classify(p.returncode,p.stdout,p.stderr)
def exact_owner(repo):
    root=Path(repo).resolve()
    raw=subprocess.check_output(['git','--no-replace-objects','-C',str(root),'show',ACT+':'+WORKFLOW],timeout=120)
    if hashlib.sha256(raw).hexdigest()!=WORKFLOW_SHA:raise ValueError('exact owner workflow mismatch')
    return raw
def derive_python(raw):
    """Read-only extract/derive Python entry, never writes or activates workflow."""
    if hashlib.sha256(raw).hexdigest()!=WORKFLOW_SHA:raise ValueError('exact owner workflow mismatch')
    text=raw.decode('utf8');begin="          python3 -I -B - >&4 <<'PY'\n";end="\n          PY\n"
    if text.count(begin)!=1 or text.count(end)!=1:raise ValueError('exact owner Python entry')
    py='\n'.join(l[10:] for l in text.split(begin,1)[1].split(end,1)[0].splitlines())+'\n'
    old="""    v = call(xr + ['metal', '--version'], 35)
    if not any(re.fullmatch(rb'Apple (?:metal|LLVM) version [0-9][^\\r\\n]*', l.strip(), re.I)
               for l in b'\\n'.join(v).splitlines()):
        raise ValueError
"""
    new="""    def metal_version_call(args, ceiling):
        remaining = end - time.monotonic()
        if remaining < 1:
            raise TimeoutError
        return subprocess.run(args, check=False, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, cwd=work, env=env,
                              timeout=min(ceiling, remaining))
    category = diagnose(metal_version_call, xr + ['metal', '--version'], 35)
    print('DUO_METAL_ADMISSION metal-version-category=' + category, flush=True)
    if category != 'ready':
        raise ValueError
"""
    if py.count(old)!=1:raise ValueError('exact version-only anchor')
    return py.replace(old,new)
