"""Exact dormant full-cap successor of fixed-category Markdown diagnostic."""
import hashlib,subprocess as sp,types
REF='62b4d6d0f017d9ba211f3b8ae29c5f0bf5a0a18d';TREE='df4bf09ebdd46e81468e2206ca7baaae0ed8443b'
ACT='5f11c8ef41703280ec4e2121f30c2f2e902f2b22'
DIAG='ci/markdown-archive-recovery-retained-diagnostic-draft/derive.py'
DIAG_PIN='a8b9c884a822ef88ab33c2eaa8bc490a87eae4e8cab10228a6eba6cd7548ba63'
ADMISSION_PIN='bd0b35144e4bc5b988064bb8d33844604b179d57cdc632b6ababa427896532d9'
PRE='4fc0f76c5d0f8c0dc11d9febfc2cf60b6f57a58ae20e203286018b6e52e36be5'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def initial(repo):
    need(git(repo,'rev-parse',REF+'^{tree}').decode().strip()==TREE,'exact diagnostic freeze')
    raw=git(repo,'show',REF+':'+DIAG);need(sha(raw)==DIAG_PIN,'exact fixed diagnostic transform')
    m=types.ModuleType('fixed_diagnostic')
    exec(compile(raw,DIAG,'exec'),m.__dict__)
    out=m.derive(m.source(repo));need(sha(out)==PRE,'exact fixed diagnostic source')
    return out
def replacements(admission):
    need(sha(admission)==ADMISSION_PIN,'exact reviewed pure admission')
    # Embed only exact public pure source, isolated namespace. No external
    # import or command or implicit module search in the generated runner.
    budget=("budget=types.ModuleType('exact_markdown_full_caps')\n"
            +"exec(compile("+repr(admission.decode())+",'exact_markdown_full_caps.py','exec'),budget.__dict__)\n")
    return [
("STATIC='MARKDOWN RETAINED EXACT SOURCE VERIFIED';SUCCESS='MARKDOWN ARCHIVE RECOVERY APPLE FIXTURE OBSERVED'\n",
 "STATIC='MARKDOWN RETAINED EXACT SOURCE VERIFIED';SUCCESS='MARKDOWN ARCHIVE RECOVERY APPLE FIXTURE OBSERVED'\n"+budget),
("SDK_SUFFIX='/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk';LIMIT=300;MAX_STREAM=1<<20",
 "SDK_SUFFIX='/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk';MAX_STREAM=1<<20"),
(" stage='PLATFORM';reason='CHECK'\n try:\n  need(platform.system()",
 " stage='ENTRY';reason='RESERVE'\n try:\n  host_start=time.monotonic();budget.host_entry(deadline-host_start)\n  end=min(deadline,host_start+budget.HOST_LIMIT)\n  stage='PLATFORM';reason='CHECK'\n  need(platform.system()"),
("  end=min(deadline,time.monotonic()+LIMIT)\n  def command(label,args,cap):\n   nonlocal stage,reason\n   stage=label;reason='RESERVE'\n   remaining=end-time.monotonic();need(remaining>5)\n   reason='BOUNDED_COMMAND'\n   r=bounded(args,min(cap,remaining-5),work,env)\n   reason='COMMAND_RESULT';need(r.returncode==0 and time.monotonic()<=end)\n   reason='CHECK';return r\n",
 "  index=0\n  def command(label,args,cap):\n   nonlocal stage,reason,index\n   stage=label;reason='RESERVE'\n   remaining=end-time.monotonic()\n   full=budget.next_host_cap(index,label,remaining);need(full==cap)\n   reason='BOUNDED_COMMAND'\n   r=bounded(args,full,work,env)\n   reason='COMMAND_RESULT';need(r.returncode==0 and time.monotonic()<=end)\n   index+=1\n   reason='CHECK';return r\n"),
("  stage='SOURCE_AFTER_FIXTURE';verify(source)\n  print(SUCCESS,flush=True)\n",
 "  stage='SOURCE_AFTER_FIXTURE';verify(source)\n  stage='FINAL_DEADLINE';need(index==len(budget.HOST_CAPS));budget.final_check(end-time.monotonic())\n  print(SUCCESS,flush=True)\n"),
("if __name__=='__main__':\n",
 """def source_outer(repo,source,deadline):
 stage='ENTRY';reason='RESERVE'
 try:
  cap=budget.source_entry(deadline-time.monotonic())
  stage='EXTRACT';reason='BOUNDED_COMMAND'
  r=bounded([sys.executable,'-I','-B',__file__,'extract','--repo',str(repo),'--source',str(source),'--deadline',str(deadline)],cap,repo,dict(os.environ))
  reason='COMMAND_RESULT';need(r.returncode==0 and not r.stdout and not r.stderr)
  stage='EXACT_SOURCE';reason='CHECK';verify(source);print(STATIC,flush=True)
  stage='HOST_ENTRY';reason='RESERVE';budget.host_entry(deadline-time.monotonic())
 except Exception:
  print('MARKDOWN RETAINED SOURCE '+stage+' '+reason+' BLOCKED',flush=True)
  raise

if __name__=='__main__':
"""),
("  elif a.mode=='source':\n   reserve(a.deadline,365);r=bounded([sys.executable,'-I','-B',__file__,'extract','--repo',str(a.repo),'--source',str(a.source),'--deadline',str(a.deadline)],60,a.repo,dict(os.environ));need(r.returncode==0 and not r.stdout and not r.stderr);verify(a.source);print(STATIC,flush=True)\n",
 "  elif a.mode=='source':source_outer(a.repo,a.source,a.deadline)\n"),
("   try:reserve(a.deadline,300)\n","   try:budget.host_entry(a.deadline-time.monotonic())\n")
]
def transform(raw,admission):
    need(sha(raw)==PRE,'exact fixed-category diagnostic preimage')
    s=raw.decode();out=s;steps=replacements(admission)
    for a,b in steps:
        need(out.count(a)==1,'unique exact source anchor')
        out=out.replace(a,b,1)
    reverse=out
    for a,b in reversed(steps):
        need(reverse.count(b)==1,'unique exact inverse anchor')
        reverse=reverse.replace(b,a,1)
    need(reverse==s,'exact inverse of source transform')
    compile(out,'full_cap_execute.py','exec')
    return out.encode()
