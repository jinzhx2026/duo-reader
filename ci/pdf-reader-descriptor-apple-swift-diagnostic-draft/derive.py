"""Dormant exact fixed-category diagnosis of PDF actual SWIFT_BLOCKED, no gate change."""
import hashlib,subprocess as sp
ACT='74d683de3bf0dfaa19b29382e2cf357dd47053e7'
RUNNER='ci/pdf-reader-descriptor-apple-host-draft/runner.py'
OUTER='ci/pdf-reader-descriptor-apple-workflow-draft/execute.py'
E02='ci/e02-printed-page-decoration-apple-outer-draft/execute.py'
PINS={RUNNER:'649597c9397045daead6436a4b2863c01e89bc272a704742d60580e157cbddf5',OUTER:'17361ffe6157d8272e3e1463bfdfdbad835e841095f5712c2d3a1a08f3f553e2',E02:'c6dbc1182a272cb4fc9d646b826bb84c3fb489689535c7bfe0a47c80f2498c99'}
RUNNER_POST='2deeb87b3cef9568e5081a39764adbb73173924ddecb2194bc0e886058168e57'
OUTER_POST='86be9240fc70489bf50471b0ef67bb9d063683a934d0682b4341eb710c7e5f06'
OLD="  stage='SWIFT';report=checked([swift,'--version'],30).decode('utf8','strict').splitlines()\n  require(sum(x.startswith('Apple Swift version ') for x in report)==1 and sum(re.fullmatch(r'Target: arm64-apple-macosx[0-9.]+',x) is not None for x in report)==1)\n"
NEW="  stage='SWIFT_COMMAND';r=command([swift,'--version'],30,work,env)\n  stage='SWIFT_RC';require(r.returncode==0)\n  stage='SWIFT_STDERR';require(not r.stderr)\n  stage='SWIFT_UTF8';report=r.stdout.decode('utf8','strict').splitlines()\n  stage='SWIFT_VERSION_COUNT';require(sum(x.startswith('Apple Swift version ') for x in report)==1)\n  stage='SWIFT_TARGET_COUNT';require(sum(re.fullmatch(r'Target: arm64-apple-macosx[0-9.]+',x) is not None for x in report)==1)\n"
OUTER_STEPS=[["RUNNER_SHA='649597c9397045daead6436a4b2863c01e89bc272a704742d60580e157cbddf5'","RUNNER_SHA='2deeb87b3cef9568e5081a39764adbb73173924ddecb2194bc0e886058168e57'"],["RUNNER_PATH='ci/pdf-reader-descriptor-apple-host-draft/runner.py'","RUNNER_PATH='ci/pdf-reader-descriptor-apple-swift-diagnostic-draft/runner.py'"],["('XCODE','IOS_SDK','MAC_SDK','SWIFT_PATH','SWIFT','COMPILE','ARCH','FIXTURE','FINAL_SOURCE','FINAL_TOOLCHAIN')","('XCODE','IOS_SDK','MAC_SDK','SWIFT_PATH','SWIFT_COMMAND','SWIFT_RC','SWIFT_STDERR','SWIFT_UTF8','SWIFT_VERSION_COUNT','SWIFT_TARGET_COUNT','COMPILE','ARCH','FIXTURE','FINAL_SOURCE','FINAL_TOOLCHAIN')"]]
STAGES=('SWIFT_COMMAND','SWIFT_RC','SWIFT_STDERR','SWIFT_UTF8','SWIFT_VERSION_COUNT','SWIFT_TARGET_COUNT')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok):
 if not ok:raise ValueError('exact diagnostic source gate')
def source(repo):
 values={}
 for p,h in PINS.items():
  raw=sp.check_output(['git','--no-replace-objects','-C',str(repo),'show',ACT+':'+p],timeout=30)
  need(sha(raw)==h);values[p]=raw
 return values
def transform(raw,pre,post,steps):
 need(sha(raw)==pre);t=raw.decode('utf8','strict');out=t
 for a,b in steps:
  need(out.count(a)==1);out=out.replace(a,b,1)
 reverse=out
 for a,b in reversed(steps):
  need(reverse.count(b)==1);reverse=reverse.replace(b,a,1)
 need(reverse==t)
 result=out.encode();need(sha(result)==post);compile(result,'diagnostic.py','exec');return result
def runner(raw):return transform(raw,PINS[RUNNER],RUNNER_POST,[(OLD,NEW)])
def outer(raw):return transform(raw,PINS[OUTER],OUTER_POST,OUTER_STEPS)
