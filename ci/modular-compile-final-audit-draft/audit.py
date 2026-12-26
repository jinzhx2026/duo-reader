"""Strict scope and exact XcodeGen 2.46.0 semantic plist output checks."""
import plistlib, re
from pathlib import Path
import gate
SPEC="2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82"
COMMON={"CFBundleIdentifier":"$(PRODUCT_BUNDLE_IDENTIFIER)","CFBundleInfoDictionaryVersion":"6.0",
        "CFBundleName":"$(PRODUCT_NAME)","CFBundleDevelopmentRegion":"$(DEVELOPMENT_LANGUAGE)",
        "CFBundleShortVersionString":"1.0","CFBundleVersion":"1","CFBundleExecutable":"$(EXECUTABLE_NAME)"}
# Explicit project.yml properties, merged with exact XcodeGen 2.46.0 defaults.
PROPERTIES={
"Config/Reader.plist":{
    "CFBundleDisplayName":"知树阅读","UILaunchScreen":{"UIColorName":"LaunchNight","UIImageName":"BookCanopy","UIImageRespectsSafeAreaInsets":True},
    "UIApplicationSceneManifest":{"UIApplicationSupportsMultipleScenes":False},
    "UISupportedInterfaceOrientations":["UIInterfaceOrientationPortrait","UIInterfaceOrientationLandscapeLeft","UIInterfaceOrientationLandscapeRight"],
    "NSLocationWhenInUseUsageDescription":"仅在使用自动书源时，按所在国家或地区筛选书源。无需精确位置，可改用手动设置。",
    "NSLocationDefaultAccuracyReduced":True,"LSSupportsOpeningDocumentsInPlace":True,
    "CFBundleDocumentTypes":[{"CFBundleTypeName":"Electronic Book","CFBundleTypeRole":"Viewer","LSHandlerRank":"Alternate",
                              "LSItemContentTypes":["org.idpf.epub-container","public.plain-text"]}]},
"Config/Share.plist":{
    "CFBundleDisplayName":"知树阅读","CFBundleShortVersionString":"$(MARKETING_VERSION)","CFBundleVersion":"$(CURRENT_PROJECT_VERSION)",
    "NSExtension":{"NSExtensionPointIdentifier":"com.apple.share-services",
                   "NSExtensionPrincipalClass":"$(PRODUCT_MODULE_NAME).ShareViewController",
                   "NSExtensionAttributes":{"NSExtensionActivationRule":'extensionItems.@count == 1 AND SUBQUERY(extensionItems, $item, $item.attachments.@count == 1 AND SUBQUERY($item.attachments, $attachment, ANY $attachment.registeredTypeIdentifiers UTI-CONFORMS-TO "org.idpf.epub-container" OR ANY $attachment.registeredTypeIdentifiers UTI-CONFORMS-TO "public.plain-text").@count == 1).@count == 1'}}}}
EXPECTED={p:{**COMMON,"CFBundlePackageType":"APPL" if p.endswith("Reader.plist") else "XPC!",**properties} for p,properties in PROPERTIES.items()}
class UniqueDict(dict):
    def __setitem__(self,k,v):
        if k in self:raise ValueError("duplicate plist dictionary key")
        super().__setitem__(k,v)
def canonical(v):return plistlib.dumps(v,fmt=plistlib.FMT_XML,sort_keys=True)
def semantic_differences(expected,actual,path="$"):
    # This runs exclusively inside the private compiler log. Bound detail.
    if isinstance(expected,dict) and isinstance(actual,dict):
        out=[]
        for k in sorted(expected.keys()-actual.keys()):out.append(path+"."+k+" missing")
        for k in sorted(actual.keys()-expected.keys()):out.append(path+"."+k+" unexpected")
        for k in sorted(expected.keys()&actual.keys()):out.extend(semantic_differences(expected[k],actual[k],path+"."+k))
        return out
    if type(expected) is not type(actual):return [path+" expected "+type(expected).__name__+" got "+type(actual).__name__]
    if isinstance(expected,list):
        out=[] if len(expected)==len(actual) else [path+" list length expected "+str(len(expected))+" got "+str(len(actual))]
        for i,(x,y) in enumerate(zip(expected,actual)):out.extend(semantic_differences(x,y,path+"["+str(i)+"]"))
        return out
    return [] if expected==actual else [path+" expected "+repr(expected)[:180]+" got "+repr(actual)[:180]]

def paths(raw):return set(raw.decode().rstrip("\0").split("\0"))-{""}
def mismatch(label,observed,expected):
    gate.need(observed==expected,label+" unexpected="+repr(sorted(observed-expected))+" missing="+repr(sorted(expected-observed)))
def verify(root,ref,prior=None):
    gate.source_input(root,ref,"project.yml",SPEC)
    initial,final=gate.reconstruct(root,ref)
    mod={x for x,v in initial.items() if v is not None};new=set(initial)-mod
    paths_expected=set(EXPECTED)
    assert not new&paths_expected
    for p in paths_expected:gate.need(gate.blob(root,ref,p,True) is None,"generated path tracked in formal ref "+p)
    actual=paths(gate.git(root,"diff","--no-ext-diff","--name-only","-z",ref,"--",*gate.SCOPE))
    extras=paths(gate.git(root,"ls-files","--others","-z","--",*gate.SCOPE))
    mismatch("tracked product changes",actual,mod)
    mismatch("untracked product paths",extras,new|paths_expected)
    for name,raw in final.items():
        path=root/name
        gate.need(path.lstat().st_mode & 0o777==0o644 and gate.regular(path)==raw,"prepared postimage "+name)
    # No symlink traversal into generated config or project.
    gate.need((root/"Config").is_dir() and not (root/"Config").is_symlink(),"Config directory")
    project=root/"DuoReader.xcodeproj"
    gate.need(project.is_dir() and not project.is_symlink(),"generated project directory")
    pbx=gate.regular(project/"project.pbxproj").decode()
    hashes={}
    for name,expected in EXPECTED.items():
        gate.need(re.search(r'\bINFOPLIST_FILE\s*=\s*"?'+re.escape(name)+r'"?\s*;',pbx) is not None,"generated project missing plist ref "+name)
        raw=gate.regular(root/name)
        gate.need(0<len(raw)<=32768 and raw.startswith(b'<?xml'),"unexpected generated plist format "+name)
        observed=plistlib.loads(raw,fmt=plistlib.FMT_XML,dict_type=UniqueDict)
        gate.need(canonical(observed)==canonical(expected),"unexpected generated plist semantics "+name+"; "+repr(semantic_differences(expected,observed)[:20])[:4096])
        hashes[name]=gate.sha(raw)
        # Only encrypted compiler log receives this exact relative file + digest.
        print("GENERATED_PLIST",name,hashes[name],flush=True)
    if prior is not None:gate.need(hashes==prior,"generated plist changed during build")
    return hashes
