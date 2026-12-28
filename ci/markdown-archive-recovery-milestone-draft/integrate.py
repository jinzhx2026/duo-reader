"""Source-only derived Markdown host instrumentation, no execution entry."""
import hashlib
from pathlib import Path
HOST="7a61e5a3a6f965fa708d9384ddd0189512590a45bc2cf385d6adae3830ba7b31"
PHASE="dbbaa02c2feefc14167493aead3daf8661d17f7e8bf88ac57a3214438e043029"
FIXTURE="c4bf7008a0a8fbe3cfb36482d1a313b4f09a6c2a4dbaf04e0b4cf27882ec856e"
def sha(x):return hashlib.sha256(x).hexdigest()
def require(x):
    if not x: raise ValueError("exact milestone integration")
def transform(prior,phase):
    require(sha(prior)==HOST and sha(phase)==PHASE)
    old=prior.decode()
    embed=("fixture_phase=types.ModuleType('fixed_markdown_fixture_phase')\n"
           +"exec(compile("+repr(phase.decode())+",'fixed_fixture_phase.py','exec'),fixture_phase.__dict__)\n")
    edits=[
      ("def host(source,work,deadline):\n",embed+"def host(source,work,deadline):\n"),
      ("   reason='COMMAND_RESULT';need(r.returncode==0 and time.monotonic()<=end)\n",
       """   reason='COMMAND_RESULT'
   if label=='FIXTURE':
    outcome,milestone=fixture_phase.classify(r.returncode,time.monotonic()<=end,r.stdout,r.stderr)
    if outcome!='success':
     print('MARKDOWN FIXTURE '+outcome+' '+milestone,flush=True)
     if outcome in ('exit-nonzero','signal','window-late') or r.returncode!=0:
      need(False)
     reason='CHECK';need(False)
   else:
    need(r.returncode==0 and time.monotonic()<=end)
"""),
      ("""  binary=work/'md-recovery-check';command('COMPILE',xr+['swiftc','-sdk',sdk,'-swift-version','5','-parse-as-library','-module-cache-path',str(work/'module-cache'),*[str(source/n) for n in PINS],'-o',str(binary)],120)
""",
      """  stage='COMPILE'
  fixed_fixture=fixture_phase.derive((source/'MarkdownRecoveryChecks.swift').read_bytes())
  need(hashlib.sha256(fixed_fixture).hexdigest()=="""+repr(FIXTURE)+""")
  fixture=work/'MarkdownRecoveryChecks.swift'
  with fixture.open('xb') as f:f.write(fixed_fixture)
  binary=work/'md-recovery-check';command('COMPILE',xr+['swiftc','-sdk',sdk,'-swift-version','5','-parse-as-library','-module-cache-path',str(work/'module-cache'),*[str(fixture if n=='MarkdownRecoveryChecks.swift' else source/n) for n in PINS],'-o',str(binary)],120)
  need(fixture.read_bytes()==fixed_fixture)
"""),
      ("""  need(r.stdout==b'MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK\\n' and r.stderr==b'')
  stage='SOURCE_AFTER_FIXTURE';verify(source)
""",
       """  need(fixture.read_bytes()==fixed_fixture)
  stage='SOURCE_AFTER_FIXTURE';verify(source)
"""),
    ]
    out=old
    for a,b in edits:
        require(out.count(a)==1)
        out=out.replace(a,b,1)
    reverse=out
    for a,b in reversed(edits): reverse=reverse.replace(b,a,1)
    require(reverse==old)
    compile(out,'fixed_markdown_host.py','exec')
    return out.encode()

def outer_marker(which,rc,out,err,old_marker):
    """Reject extra bytes; reconstruct optional nested marker from fixed schema."""
    prefix=b'MARKDOWN FIXTURE '
    if not (which=='HOST' and type(rc) is int and rc!=0 and out.startswith(prefix)):
        return old_marker(which,rc,out,err)
    line,sep,remain=out.partition(b'\n')
    if sep!=b'\n': raise ValueError("malformed fixed marker")
    fields=line.removeprefix(prefix).split(b' ')
    outcomes=(b'invalid-observation',b'fixture-output-unrecognized',b'window-late',b'signal',b'exit-nonzero',b'fixture-check-blocked')
    milestones=(b'none',b'entry',b'root-ready',b'initial-admission',b'matching-input',b'changed-rejected',b'restored',b'bad-bytes-rejected',b'names-rejected',b'symlink-rejected')
    if len(fields)!=2 or fields[0] not in outcomes or fields[1] not in milestones:
        raise ValueError("unknown fixed marker")
    allowed=old_marker(which,rc,remain,err)
    if not allowed or allowed[0] not in ('MARKDOWN RETAINED HOST FIXTURE COMMAND_RESULT BLOCKED','MARKDOWN RETAINED HOST FIXTURE CHECK BLOCKED'):
        raise ValueError("not same fixture stage")
    return ['MARKDOWN FIXTURE '+fields[0].decode()+' '+fields[1].decode()]+allowed
