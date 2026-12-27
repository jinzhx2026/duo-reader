"""Optional future diagnostic for one original pinned compile argv; no host launch here."""
import os, re, selectors, signal, stat, subprocess, time
from pathlib import Path

MAX=65536
PATTERNS={
    'MODULE_IMPORT':rb"(?:no such module|could not build(?: objective-c| c)? module)[^\r\n]*czlib",
    'C_HEADER':rb"['\"]?(?:zlib\.h|shim\.h)[^\r\n]*(?:file not found|no such file)|could not find[^\r\n]*zlib\.h",
    'GNU_COOKIE':rb"cannot find[^\r\n]*(?:fopencookie|cookie_io_functions_t)[^\r\n]*in scope",
    'DRIVER_OPTION':rb"unknown argument|unsupported option|invalid value[^\r\n]*(?:swift-version|emit-module)",
    'NATIVE_LINK':rb"undefined reference|cannot find -lz|link command failed",
    'FRONTEND_SIGNAL':rb"compile command failed due to signal [0-9]+",
    'FRONTEND_CRASH':rb"stack dump|please submit a bug report",
    'SWIFT_TYPECHECK':rb"(?:cannot convert|type .*? has no member|ambiguous use|value of type .*? has no member)",
}
FIXED={'DRIVER_START_FAILED','TIMEOUT','CAP_LIMIT','SIGNAL','DRIVER_EXIT_UNKNOWN','DRIVER_EXIT_MULTIPLE',
       'SO_MISSING','SO_EMPTY','SO_INVALID','MODULE_MISSING','MODULE_EMPTY','MODULE_INVALID','OUTPUTS_PRESENT'}
FIXED.update('DRIVER_EXIT_'+k for k in PATTERNS)
def kind(path):
    try: st=path.lstat()
    except FileNotFoundError: return 'MISSING'
    except OSError: return 'INVALID'
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:return 'INVALID'
    return 'NONEMPTY' if st.st_size>0 else 'EMPTY'
def categorize(code,stderr,so='MISSING',module='MISSING'):
    if code is None:return 'DRIVER_START_FAILED'
    if code<0:return 'SIGNAL'
    if code==0:
        return 'SO_'+so if so!='NONEMPTY' else ('MODULE_'+module if module!='NONEMPTY' else 'OUTPUTS_PRESENT')
    if len(stderr)>MAX:return 'CAP_LIMIT'
    messages=[]
    for line in stderr.splitlines():
        # Only a recognized diagnostic prefix is eligible; never scan note/source/path text.
        line=re.sub(rb"^[^:\r\n]+:[0-9]+:[0-9]+: ",b"",line,count=1)
        token=re.match(rb"^(?:(?:fatal )?error: |(?:/usr/bin/|/bin/)?ld(?:\.[A-Za-z0-9]+)?: )(.*)$",line,re.I)
        if token:messages.append(token.group(1))
        elif line.startswith(b"Stack dump:"):messages.append(line)
    cats=[k for k,p in PATTERNS.items() if any(re.match(p,m,re.I) for m in messages)]
    return 'DRIVER_EXIT_'+('MULTIPLE' if len(cats)>1 else cats[0] if cats else 'UNKNOWN')
def render_marker(category):
    if category not in FIXED: raise ValueError("not an allowlisted diagnostic category")
    return 'DOCX STOCK PARSER ZIP DIAGNOSTIC '+category
def capture(argv,deadline_seconds=None,cap=MAX):
    """No edits to argv/environment, no stderr output or retained file."""
    test_session=deadline_seconds is not None
    try:
        p=subprocess.Popen(argv,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,start_new_session=test_session)
    except OSError:return None,b'',None
    due=None if deadline_seconds is None else time.monotonic()+deadline_seconds
    raw=bytearray()
    stop=None
    overflow=False
    def kill_test_session():
        if not test_session:raise RuntimeError("attempt to kill non-test group")
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
    with selectors.DefaultSelector() as mux:
        mux.register(p.stderr,selectors.EVENT_READ)
        while True:
            left=None if due is None else due-time.monotonic()
            if left is not None and left <= 0:
                stop='TIMEOUT';kill_test_session();break
            events=mux.select(left)
            if not events:
                if due is None:continue
                stop='TIMEOUT';kill_test_session();break
            b=os.read(p.stderr.fileno(),8192)
            if not b:break
            keep=max(0,cap-len(raw))
            raw.extend(b[:keep])
            if len(b)>keep:overflow=True
    p.stderr.close()
    try:code=p.wait(timeout=None if due is None else max(0,due-time.monotonic()))
    except subprocess.TimeoutExpired:
        stop=stop or 'TIMEOUT';kill_test_session();code=p.wait()
    if stop is None and code>0 and overflow:stop="CAP_LIMIT"
    return code,bytes(raw),stop
def run_original(shell_zip_argv,library,swiftmodule):
    # Future caller passes the exact original shell-produced argument array and output paths.
    # Premature existing output is invalid; never let an old .so satisfy the success check.
    if kind(library)!='MISSING':return 'SO_INVALID'
    if kind(swiftmodule)!='MISSING':return 'MODULE_INVALID'
    code,raw,stop=capture(shell_zip_argv)
    category=stop or categorize(code,raw,kind(library),kind(swiftmodule))
    return category

if __name__=='__main__':
    import sys
    if len(sys.argv)<6 or sys.argv[3]!='--':
        sys.exit(2)
    try:
        category=run_original(sys.argv[4:],Path(sys.argv[1]),Path(sys.argv[2]))
        print(render_marker(category))
    except Exception:
        # The untouched outer script records fixed ZIP_BUILD FAIL, no tracebacks.
        sys.exit(2)
