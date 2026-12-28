"""Prepare a single exact optional Markdown hosted workflow; no activation."""
from hashlib import sha256
import inspect,re,subprocess,sys,types
from pathlib import Path
from integrate import outer_marker
HERE=Path(__file__).resolve().parent
DIR='ci/markdown-archive-recovery-milestone-draft'
OLD='ci/markdown-archive-recovery-full-cap-outer-draft'
GEN_SHA='f3a7e5fe73fb7e324567e86fff1ed9e36ef2cf19bf1733986a70dd68235eb686'
RUN_SHA='d3558ed2ea07d474dc4df68404663e8643129ba9b02d54117857bf5a8f06530b'
NEW='.github/workflows/duo-markdown-archive-recovery-milestones-v1.yml'
MESSAGE='Observe exact Markdown fixture failure milestones [duo-markdown-archive-recovery-milestones-v1]'
NEW_HOST='6897bf6ed6c90803e7b27b3abbba362d5805a4d6aa0eea4eacbe10b96739d066'
EXTRA={'derive.py':'dbbaa02c2feefc14167493aead3daf8661d17f7e8bf88ac57a3214438e043029',
       'integrate.py':'f9e58b28793d9931c3c731ffcf0da91204bedc9e2880ae828457020fc5381d77'}
def sha(x):return sha256(x).hexdigest()
def need(x):
 if not x: raise ValueError("exact renderer admission")
def git(repo,*a):
 return subprocess.check_output(('git','--no-replace-objects','-C',str(repo),*a),timeout=90)
def source(repo,parent,leaf,pin):
 raw=git(repo,'show',parent+':'+leaf);need(sha(raw)==pin);return raw
def outer(raw):
 need(sha(raw)==RUN_SHA);s=raw.decode()
 anchor="# Also verify all declared source/fixture/text pins; no nested Git/child."
 e=(
 "extension=types.ModuleType('milestone_extension');"
 "exec(compile(get("+repr(DIR+"/integrate.py")+"),'milestone_extension.py','exec'),extension.__dict__)\n"
 "out=extension.transform(out,get("+repr(DIR+"/derive.py")+"))\n"
 "need(hashlib.sha256(out).hexdigest()=="+repr(NEW_HOST)+")\n")
 need(s.count(anchor)==1);s=s.replace(anchor,e+anchor,1)
 anchor="def hosted_identity(environ):"
 need(s.count(anchor)==1);s=s.replace(anchor,inspect.getsource(outer_marker)+"\n"+anchor,1)
 anchor="for line in marker_lines(which,rc,out,err):print(line,flush=True)"
 need(s.count(anchor)==1);s=s.replace(anchor,"for line in outer_marker(which,rc,out,err,marker_lines):print(line,flush=True)",1)
 compile(s,'fixed_markdown_outer.py','exec')
 return s.encode()
def render(repo,parent):
 need(re.fullmatch("[0-9a-f]{40}",parent) and git(repo,'rev-parse','HEAD').decode().strip()==parent)
 old=types.ModuleType("old_full_cap_generator");old.__file__="<pinned-old-generator>"
 exec(compile(source(repo,parent,OLD+"/generate.py",GEN_SHA),old.__file__,"exec"),old.__dict__)
 for n,p in EXTRA.items():source(repo,parent,DIR+"/"+n,p);old.PINS[DIR+"/"+n]=p
 old.NEW=NEW;old.MESSAGE=MESSAGE;old.DERIVED=NEW_HOST
 runner=outer(source(repo,parent,OLD+"/runner.py",RUN_SHA))
 old.RUNNER_SHA=sha(runner)
 return old.preview(repo,parent,runner)
if __name__=="__main__":
 print(render(Path(sys.argv[1]).resolve(),sys.argv[2]),end="")
