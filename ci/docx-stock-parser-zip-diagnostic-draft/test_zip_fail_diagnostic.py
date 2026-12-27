import json, os, pathlib, signal, sys, tempfile
import zip_fail_diagnostic as z
from zip_fail_diagnostic import capture, categorize, kind, render_marker, run_original, MAX
S='SECRET_SYNTHETIC_CANARY_DO_NOT_LOG'
checks=[
 (1, f"/internal/{S}.swift:10:20: error: no such module 'CZlib'".encode(),'MISSING','MISSING','DRIVER_EXIT_MODULE_IMPORT'),
 (1,b"fatal error: 'zlib.h' file not found",'MISSING','MISSING','DRIVER_EXIT_C_HEADER'),
 (1,b"error: cannot find 'fopencookie' in scope",'MISSING','MISSING','DRIVER_EXIT_GNU_COOKIE'),
 (1,b'ld: cannot find -lz','MISSING','MISSING','DRIVER_EXIT_NATIVE_LINK'),
 (1,b'Stack dump: x','MISSING','MISSING','DRIVER_EXIT_FRONTEND_CRASH'),
 (1,b'error: compile command failed due to signal 9','MISSING','MISSING','DRIVER_EXIT_FRONTEND_SIGNAL'),
 (1,b'error: cannot convert value','MISSING','MISSING','DRIVER_EXIT_SWIFT_TYPECHECK'),
 (1,b'error: unknown argument','MISSING','MISSING','DRIVER_EXIT_DRIVER_OPTION'),
 (1,b'NO KNOWN TYPE','MISSING','MISSING','DRIVER_EXIT_UNKNOWN'),
 (1,b"error: no such module 'CZlib'\nerror: cannot convert value",'MISSING','MISSING','DRIVER_EXIT_MULTIPLE'),
 (-9,b'','MISSING','MISSING','SIGNAL'),
 (None,b'','MISSING','MISSING','DRIVER_START_FAILED'),
 (1,b'x'*(MAX+1),'MISSING','MISSING','CAP_LIMIT'),
 (0,b'','MISSING','NONEMPTY','SO_MISSING'),
 (0,b'','EMPTY','NONEMPTY','SO_EMPTY'),
 (0,b'','INVALID','MISSING','SO_INVALID'),
 (0,b'','NONEMPTY','MISSING','MODULE_MISSING'),
 (0,b'','NONEMPTY','EMPTY','MODULE_EMPTY'),
 (0,b'','NONEMPTY','INVALID','MODULE_INVALID'),
 (0,b'','NONEMPTY','NONEMPTY','OUTPUTS_PRESENT'),
]
for code,diag,so,module,want in checks:
    got=categorize(code,diag,so,module)
    assert got==want and S not in render_marker(got)
try:render_marker(S)
except ValueError:pass
else:raise AssertionError('would emit uncontrolled diagnostic')
with tempfile.TemporaryDirectory() as td:
    root=pathlib.Path(td)
    so=root/'libsomething.so';module=root/'something.swiftmodule'
    call=lambda command:[sys.executable,'-c',command]
    assert run_original(call(f'import sys; print({S!r}); print({S!r},file=sys.stderr); sys.exit(1)'),so,module)=='DRIVER_EXIT_UNKNOWN'
    assert run_original(call('pass'),so,module)=='SO_MISSING'
    assert run_original(call(f'from pathlib import Path; Path({str(so)!r}).touch()'),so,module)=='SO_EMPTY'
    so.unlink()
    assert run_original(call(f'from pathlib import Path; Path({str(so)!r}).write_bytes(b"ok"); Path({str(module)!r}).touch()'),so,module)=='MODULE_EMPTY'
    assert run_original(call('raise SystemExit(1)'),so,module)=='SO_INVALID'
    assert capture(call('import signal,os; os.kill(os.getpid(),signal.SIGTERM)'),1)[0] == -signal.SIGTERM
    assert capture(call('import time; time.sleep(10)'),0.05)[2]=='TIMEOUT'
    assert capture(call('import sys; sys.stderr.write("a"*2048); sys.exit(1)'),1,1024)[2]=='CAP_LIMIT'
    assert capture(call('import sys; sys.stderr.write("a"*2048)'),None,1024)==(0,b'a'*1024,None)
    assert categorize(1,b'/tmp/no such module CZlib.swift:10:20: error: cannot open file')=='DRIVER_EXIT_UNKNOWN'
    assert categorize(1,b'/tmp/file.swift:10:20: note: error: no such module CZlib')=='DRIVER_EXIT_UNKNOWN'
    assert capture([str(root/'nonexistent')],1)==(None,b'',None)
    so.unlink();module.unlink()
    source_flags=['-swift-version','5','-I',str(root/'SPI canary path'),'-Xcc','-D_GNU_SOURCE=1','-emit-library','-emit-module']
    verify_argv='from pathlib import Path; import sys; assert sys.argv[1:]=='+repr(source_flags)+'; Path('+repr(str(so))+').write_bytes(b"so"); Path('+repr(str(module))+').write_bytes(b"module")'
    assert run_original(call(verify_argv)+source_flags,so,module)=='OUTPUTS_PRESENT'
    group=os.getpgrp()
    assert capture(call(f'import os; assert os.getpgrp()=={group}'))==(0,b'',None)
    assert capture(call(f'import os; assert os.getpgrp()!= {group}'),1)==(0,b'',None)
    class OnceEmpty:
        def __init__(self): self.real=real_class();self.once=False
        def __enter__(self): self.real.__enter__();return self
        def __exit__(self,*a): return self.real.__exit__(*a)
        def register(self,*a): return self.real.register(*a)
        def select(self,wait):
            if not self.once:
                self.once=True;assert wait is None;return []
            return self.real.select(wait)
    real_class=z.selectors.DefaultSelector
    z.selectors.DefaultSelector=OnceEmpty
    try:
        assert capture(call(f'import os; assert os.getpgrp()=={group}'))==(0,b'',None)
    finally:z.selectors.DefaultSelector=real_class
print('ZIP diagnostic synthetic and reversible process checks PASS; fixed marker only')
