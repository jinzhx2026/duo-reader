"""Exact current OS source and narrow inherited native helpers only."""
import hashlib,subprocess as sp,types,sys
from pathlib import Path
SRC='ci/d06-current-os-revoke-draft';REF='80bc0fcee5d9c200f55d36e2ba25d592d1a86833';TREE='2b77e847b09e4674c46e6a137f1bc2e50cccdaff'
PINS={'D06CurrentOSRevokeTests.swift':'166a164e5c20f36d78a95215dc05f11977544002a7a7a0b4dca8a4bf0de2bb10','README.md':'3934d66fffdd2ceeab4b944c2edb560f5a771c8abf164a4d9c329677601b2b51','audit.py':'7a75c416a65cba267efb5c7a2db5edc240095cd78e20dbb4f56727abf5dcd5a2','prepare.py':'17fad95bf382357eae03f22afd96ecb040c99970ad199b43aa3d7b6003ab8602','test_source.py':'5ca95b53513a14f81465d73e5f253144d7c8f2502a5748164b174e544c1ffff5'}
OLD='ci/f02-f03-migration-preflight-v2-draft/support.py';OLD_SHA='b085cd47932eee7b74b6e28cae1455ed5a7bd98e997bcff9f0c0d86b629f20f2';OLD_REF='e2440e664c46a64a5d679dd989ee54a1b113bdc3';OLD_TREE='e97b300626030aa90fae883e4842ff40da1a052b'
BUILD='ci/k2-note-source-lifecycle-draft/build_exec.py';BUILD_SHA='592a000a96f224b0163f47aa13475c2aeb888e929c7e4b22b069112d24730c9e';BUILD_REF='191ae65ea9e0b82bf4aa5af7c0ad85f2bb891a5e';BUILD_TREE='dc97a524c38dd3d79dc99ddd10432f7bda259f25'
CAP='ci/coredevice-phone-capability-runtime-v2-draft/diagnostic.py';CAP_SHA='cdceb727244f297813599ca8f45657ffbf48dac209e47f80780083c6164d506f';CAP_REF='8d295cb83805a06a1823a984781165502069bf05';CAP_TREE='ac21356596221ea38a2c86f3a2010defd3084e1f'
RT='ci/duo-pose-runtime-install-draft/run.py';RT_SHA='d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649';RT_REF='a6351de1e69a93fae2b8ef6fded8af04e3927257';RT_TREE='a7709e73cd6e0f9d279a5c4c1462f043480f76f3'
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';PREFIX='DuoD06CurrentOS-'
DIR='ci/d06-current-os-revoke-native-draft'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],stderr=sp.PIPE,timeout=120)
def exact(repo,n,h,ref):
 p=repo/n;b=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show',ref+':'+n)==git(repo,'show','HEAD:'+n),'exact frozen input '+n);return b
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def modules(repo):
 repo=Path(repo).resolve()
 for ref,t in ((REF,TREE),(OLD_REF,OLD_TREE),(BUILD_REF,BUILD_TREE),(CAP_REF,CAP_TREE),(RT_REF,RT_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact source freeze');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',SRC)==git(repo,'ls-tree','-r',REF,'--',SRC),'exact frozen current OS candidate inventory')
 for n,h in PINS.items():exact(repo,SRC+'/'+n,h,REF)
 prep=module(exact(repo,SRC+'/prepare.py',PINS['prepare.py'],REF),repo/SRC/'prepare.py','d06_current_os_source')
 evidence=module(exact(repo,SRC+'/audit.py',PINS['audit.py'],REF),repo/SRC/'audit.py','d06_current_os_audit')
 old=module(exact(repo,OLD,OLD_SHA,OLD_REF),repo/OLD,'d06_exact_native_helpers');b,h,life,replay=old.modules(repo)
 scope=module(exact(repo,prep.SCOPE,prep.SCOPE_SHA,prep.ACT),repo/prep.SCOPE,'d06_selected_current_scope');v,metal,fl,audit=scope.inputs(repo)
 collector=b.module(repo,scope.COLLECT,scope.COLLECT_SHA);host=b.module(repo,b.HOST,b.HOST_SHA)
 rtm=module(exact(repo,RT,RT_SHA,RT_REF),repo/RT,'d06_approved_runtime')
 raw=exact(repo,CAP,CAP_SHA,CAP_REF).decode();a=raw.index('def checked_runtime(');z=raw.index('def runtime_admit(',a);pure=types.ModuleType('d06_runtime_gate')
 pure.__dict__.update(_need=need,RT=rtm.RT,MODEL_TYPE=h.TYPE);exec(compile(raw[a:z],CAP,'exec'),pure.__dict__)
 need(rtm.LIST==['xcrun','simctl','list','runtimes','-j'] and rtm.INSTALL==['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3'] and rtm.TIMEOUT==540,'exact actual runtime provision')
 raw=exact(repo,BUILD,BUILD_SHA,BUILD_REF).decode();a=raw.index('def execute_build(');z=raw.index(" s.donor_guard(root,manifest,scope);folder=root/'donor'",a);build=types.ModuleType('d06_current_one_app_build')
 import os,re
 build.__dict__.update(os=os,re=re,sys=sys,Path=Path)
 exec(compile(raw[a:z]+' return app\n',BUILD,'exec'),build.__dict__)
 return types.SimpleNamespace(prep=prep,evidence=evidence,b=b,h=h,life=life,replay=replay,scope=scope,v=v,metal=metal,fl=fl,audit=audit,collector=collector,host=host,rtm=rtm,pure=pure,build=build)
def stage(repo,root,m):
 root=Path(root).resolve();need(not root.exists(),'fresh disjoint source family');root.mkdir(mode=0o700)
 fixture=exact(repo,SRC+'/D06CurrentOSRevokeTests.swift',PINS['D06CurrentOSRevokeTests.swift'],REF)
 _,source,rows=m.prep.render(repo,fixture);m.prep.guard(m.scope,rows);app=root/'app';app.mkdir(mode=0o700)
 for n,raw in rows.items():
  p=app/n;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as f:f.write(raw)
  p.chmod(0o644)
 manifest=m.prep.hashes(rows);m.scope.source_guard(app,manifest);return manifest
def facts(repo,m):
 _,_,rows=m.prep.render(repo,exact(repo,SRC+'/D06CurrentOSRevokeTests.swift',PINS['D06CurrentOSRevokeTests.swift'],REF));m.prep.guard(m.scope,rows);return m.prep.hashes(rows)
def build_tuple(m):
 return m.prep,None,m.b,m.h,m.life,m.replay,m.scope,m.v,m.metal,m.fl,m.audit,m.collector,m.host
