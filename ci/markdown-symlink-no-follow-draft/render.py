"""Offline renderer for exactly the synthetic Markdown no-follow hosted fixture."""
import hashlib,subprocess as sp,sys,types,re
from pathlib import Path
OLD=".github/workflows/duo-markdown-archive-recovery-milestones-v1.yml"
OLD_SHA="2c573bbaafcd0cb71db80d9b23c42cde15f6399b7e7f72efe20187152b97ad8f"
NEW=".github/workflows/duo-markdown-archive-recovery-no-follow-v1.yml"
MESSAGE="Verify exact Markdown archive terminal no-follow fixture [duo-markdown-archive-recovery-no-follow-v1]"
DIR="ci/markdown-symlink-no-follow-draft"
MILE="ci/markdown-archive-recovery-milestone-draft"
BASE="ci/markdown-archive-recovery-full-cap-outer-draft/generate.py"
BASE_SHA="f3a7e5fe73fb7e324567e86fff1ed9e36ef2cf19bf1733986a70dd68235eb686"
HOST="dda0b6ee414cdb3b5377244352179e48b04951e50452df636f2be6bbf7f91bc6"
PINS={
 DIR+"/derive.py":"3aff5fea43738d2078159fdb72aa1902b2ca12ac47500640369016174cdbadeb",
 DIR+"/integrate.py":"0ed64c944f700446176481fc3972c743385b120ae08d851795fb280b5612df8d",
 MILE+"/derive.py":"dbbaa02c2feefc14167493aead3daf8661d17f7e8bf88ac57a3214438e043029",
 MILE+"/integrate.py":"f9e58b28793d9931c3c731ffcf0da91204bedc9e2880ae828457020fc5381d77",
}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x):
 if not x:raise ValueError("exact no-follow renderer")
def git(repo,*a):return sp.check_output(("git","--no-replace-objects","-C",str(repo),*a),timeout=60)
def checked(repo,p,leaf,digest):
 raw=git(repo,'show',p+':'+leaf);need(sha(raw)==digest);return raw
def transform_outer(raw):
 need(sha(raw)==OLD_SHA)
 s=raw.decode()
 begin='          python3 -I -B - <<\'PY\'\n'
 need(s.count(begin)==1 and '\n          runtime(' in s)
 head,payload=s.split(begin)
 body=payload.split('\n          runtime(',1)[0]
 body='\n'.join(l.removeprefix("          ") for l in body.splitlines())+'\n'
 pairs=[
   ("with target.open('xb') as f:f.write(out)",
    "nofollow=types.ModuleType('nofollow');exec(compile(get("+repr(DIR+"/integrate.py")+"),'nofollow.py','exec'),nofollow.__dict__)\n"
    "out=nofollow.transform(out,get("+repr(MILE+"/derive.py")+"),get("+repr(DIR+"/derive.py")+"))\n"
    "need(hashlib.sha256(out).hexdigest()=="+repr(HOST)+")\nwith target.open('xb') as f:f.write(out)"),
   ("b'names-rejected',b'symlink-rejected'","b'names-rejected',b'link-ready',b'link-rejected',b'direct-restored',b'symlink-rejected'"),
 ]
 for a,b in pairs:
  need(body.count(a)==1);body=body.replace(a,b,1)
 compile(body,"nofollow_outer.py","exec")
 return head,begin,body
def render(repo,p):
 need(re.fullmatch("[a-f0-9]{40}",p) and git(repo,"rev-parse","HEAD").decode().strip()==p)
 for n,h in PINS.items():checked(repo,p,n,h)
 old=types.ModuleType("old_generator")
 exec(compile(checked(repo,p,BASE,BASE_SHA),BASE,"exec"),old.__dict__)
 old.NEW=NEW;old.MESSAGE=MESSAGE;old.DERIVED=HOST;old.PINS.update(PINS)
 config=old.configuration(repo,p)
 head,begin,body=transform_outer(checked(repo,p,OLD,OLD_SHA))
 head=head.replace(OLD,NEW)
 head=re.sub(r"(github.event.before == ')[a-f0-9]{40}(')",lambda x:x[1]+p+x[2],head)
 head,n=re.subn(r"(github.event.head_commit.message == ')[^']+(')",lambda x:x[1]+MESSAGE+x[2],head)
 need(n==1 and "group: duo-f04-independent-host-273" in head)
 return head+begin+''.join("          "+l+"\n" for l in body.splitlines())+"          runtime("+repr(config)+")\n          PY\n"
if __name__=="__main__":print(render(Path(sys.argv[1]).resolve(),sys.argv[2]),end="")
