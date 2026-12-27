"""Dormant selected36 current D06 real-OS grant/revoke lifecycle candidate."""
import argparse,hashlib,json,os,subprocess as sp,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
ACT='79523b11180041ffaadcdb7b52a444a700226812';TREE='f3977b8ff6d90bd003c10eab9f5b573137f721b7'
DOC='38556b6b1240dc225e1bee7a3f69cba8a87c1e51';DOC_TREE='ccab4f2d012dda7a0a0a55c9b800f4e9fdf0e815'
NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='2ba5a189f6e8a13ebe915d7a4be1aab574f7332e4ff1c774d4381fd12695ea73'
WF='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml';WF_SHA='edfead0d5c03c4d7d06bc2d9f2efc7b3b894a03c66fd23153815702957f9fc8a'
SCOPE='ci/combined36-f02-f03-e06-d06-compile-v2-draft/scope.py';SCOPE_SHA='05ed01c3507c7f84ffa93b1e5c8c8b9f618075a86552cda75ce5b5f5c43d9f08'
FULL='b628f89749ef9e42fccb378c47c8e20a772a130fade510cc0899c3b78b31942f'
POLICY='DuoReader/SourcePolicy.swift';PRE='f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d'
FIXTURE='DuoReaderUITests/D06CurrentOSRevokeTests.swift';FIXTURE_SHA='166a164e5c20f36d78a95215dc05f11977544002a7a7a0b4dca8a4bf0de2bb10'
POST='42efef07c25749bb41c50d44a9b64433c8d4a10c1985420075d42e4ee20becad';FINAL='99ac39be697fdee71695ef6c91c20a3af57933333e4234faad1ec3f4f546248f'
CASES=('DuoReaderUITests/D06CurrentOSRevokeTests/testActualGrantBeforeHostRevoke','DuoReaderUITests/D06CurrentOSRevokeTests/testActualDeniedAfterHostRevokeAndReopen')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def hashes(rows):return {n:sha(x) for n,x in rows.items()}
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,stderr=sp.PIPE)
def exact(repo,n,h,ref):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show','HEAD:'+n),'exact current source '+n);return raw
def transforms():
 a='    private var locationRequest: CLLocationManager?\n'
 b=a+r'''    #if targetEnvironment(simulator)
    private let d06CurrentAuditInstance = UUID().uuidString
    var d06CurrentOSAuditEnabled: Bool {
        ArchiveAudit.enabled && ProcessInfo.processInfo.arguments.contains("-d06CurrentOSAudit")
        && !testingChanges && !ProcessInfo.processInfo.arguments.contains("-regionProof")
        && !ProcessInfo.processInfo.arguments.contains("-accountProof")
    }
    func d06CurrentOSState(system: String?, active: Bool) -> String {
        let auth: String
        switch manager.authorizationStatus {
        case .notDetermined: auth = "notDetermined"
        case .denied: auth = "denied"
        case .restricted: auth = "restricted"
        case .authorizedWhenInUse: auth = "authorizedWhenInUse"
        case .authorizedAlways: auth = "authorizedAlways"
        @unknown default: auth = "unknown"
        }
        let net = online.map { $0 ? "online" : "offline" } ?? "unknown"
        let mainland = shop?.uppercased() == "CHN" || SourcePolicy.valid(system) == "CN"
        let permit = downloadPermit(system: system).map { $0.scope == .us ? "us" : "general" } ?? "none"
        return "auth=\(auth);phase=\(active);ready=\(shopReady);net=\(net);mainland=\(mainland);country=\(country != nil);projected=\(authorizedSourceCountry != nil);checking=\(checking);request=\(locationRequest != nil);permit=\(permit);instance=\(d06CurrentAuditInstance);session=\(session);generation=\(generation)"
    }
    func d06CurrentOSClosed() {
        guard d06CurrentOSAuditEnabled else { return }
        ArchiveAudit.record("D06_CURRENT_OS_CLOSE " + d06CurrentOSState(system: nil, active: false))
    }
    #endif
'''
 c='    private var directSources: [BookSource] {'
 d='''    @ViewBuilder private var d06CurrentScopeRow: some View {
        let actual = Text("自动书源 · " + scope.rawValue).accessibilityIdentifier("scope-" + scope.rawValue)
        #if targetEnvironment(simulator)
        if locator.d06CurrentOSAuditEnabled {
            actual.accessibilityValue(locator.d06CurrentOSState(system: fallbackRegion, active: phase == .active))
        } else { actual }
        #else
        actual
        #endif
    }
'''+c
 e='                Text("自动书源 · " + scope.rawValue).accessibilityIdentifier("scope-" + scope.rawValue)'
 f='                d06CurrentScopeRow'
 g='            CollectionBack(title: "免费书源", close: closeStore, beforeClose: { locator.clear() })'
 h='''            CollectionBack(title: "免费书源", close: closeStore, beforeClose: {
                locator.clear()
                #if targetEnvironment(simulator)
                locator.d06CurrentOSClosed()
                #endif
            })'''
 return tuple((x.encode(),y.encode()) for x,y in ((a,b),(c,d),(e,f),(g,h)))
def instrument(raw,reverse=False):
 pairs=transforms()
 if reverse:pairs=tuple((b,a) for a,b in pairs[::-1])
 for a,b in pairs:
  need(raw.count(a)==1,'exact unambiguous passive instrumentation anchor');raw=raw.replace(a,b,1)
 return raw
def render(repo,fixture):
 repo=Path(repo).resolve()
 for ref,t in ((ACT,TREE),(DOC,DOC_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact actual compile provenance');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 exact(repo,WF,WF_SHA,ACT);note=git(repo,'show',DOC+':'+NOTE)
 need(sha(note)==NOTE_SHA and b'52099995241' in note and ACT.encode() in note and b'actualAppCompile=true, actualNativeTest=false' in note,'actual selected36 compile-only evidence')
 b=exact(repo,SCOPE,SCOPE_SHA,ACT);m=types.ModuleType('d06_current_os_exact_scope');m.__file__=str(repo/SCOPE);exec(compile(b,m.__file__,'exec'),m.__dict__)
 source=m.source_rows(repo);need(len(source)==131 and sha(canon(hashes(source)))==FULL and sha(source[POLICY])==PRE and FIXTURE not in source,'exact actual selected36 full map')
 need(sha(fixture)==FIXTURE_SHA,'exact new XCTest fixture')
 patch=instrument(source[POLICY]);need(instrument(patch,True)==source[POLICY],'exact reversible passive-only source')
 rows={**source,POLICY:patch,FIXTURE:fixture};need(len(rows)==132 and {n for n in source if rows[n]!=source[n]}=={POLICY},'one existing source and one new test only')
 return m,source,rows
def guard(m,rows):
 need(sha(rows[POLICY])==POST and sha(canon(hashes(rows)))==FINAL,'exact passive postimage and full inventory')
 targets=m.targets(rows);need({n:len(v) for n,v in targets.items()}=={'DuoReader':82,'BookShare':2,'DuoReaderUITests':17},'strict complete target inventory')
 return dict(sourceMapSHA256=FINAL,sourceFiles=len(rows),policySHA256=POST,cases=CASES,targetPaths={n:dict(count=len(v),sha256=sha(canon(v))) for n,v in targets.items()})
def prepare(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve();need(not out.exists() and out.parent.is_dir() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint candidate directory')
 p=HERE/'D06CurrentOSRevokeTests.swift';need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'exact regular fixture')
 m,source,rows=render(repo,p.read_bytes());receipt=guard(m,rows);out.mkdir(mode=0o700)
 for n,b in rows.items():
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as f:f.write(b)
  p.chmod(0o644)
 m.source_guard(out,hashes(rows));return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();os.umask(0o077);print(canon(prepare(a.repo,a.out)).decode())
