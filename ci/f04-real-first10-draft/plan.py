"""Exact dormant build/start command plan; not a native lifecycle or dispatch."""
from pathlib import Path
import uuid
CASE='DuoReaderUITests/F04LateEndpointTests/testRealFilesLateCitationEndpoint'
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner'
DONORS=tuple('com.jin.f04late.'+x for x in 'abc')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def uid(u):need(type(u) is str and str(uuid.UUID(u)).upper()==u,'actual owned UUID');return u
def build_commands(root,xcodegen):
 root,xcodegen=Path(root),Path(xcodegen)
 need(root.is_absolute() and xcodegen.is_absolute() and root.resolve()==root,'private owned source/tool path')
 args=['-destination','generic/platform=iOS Simulator','-configuration','Debug','-sdk','iphonesimulator','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=NO']
 cmds=[]
 for role in ('A','B','C'):
  p=root/'donors'/role
  cmds.append((p,[str(xcodegen),'generate','--spec','project.yml']))
  cmds.append((p,['xcodebuild','build','-quiet','-project','OrbitCourier.xcodeproj','-scheme','OrbitCourier','-derivedDataPath',str(p/'derived'),*args]))
 p=root/'product';cmds.append((p,[str(xcodegen),'generate','--spec','project.yml']))
 cmds.append((p,['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath',str(p/'derived'),*args,'DUO_HINGE_FLAG=HAS_XCUI_HINGE SHELF76']))
 return cmds
def test_command(plan,u,out):
 plan,out=Path(plan),Path(out);need(plan.is_absolute() and out.is_absolute() and plan.name=='DuoReader_iphonesimulator27.3-arm64.xctestrun' and out.name=='F04Late.xcresult','exact private plan/result paths')
 return ['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+uid(u),'-parallel-testing-enabled','NO','-resultBundlePath',str(out),'-only-testing:'+CASE]
