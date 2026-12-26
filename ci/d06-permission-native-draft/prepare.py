"""Distinct passive D06 permission UI test after actual compiled final30."""
import hashlib,importlib.util,json,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/d06-permission-native-draft"
PRIOR="ci/d07-directory-entry-followup/run.py"
PRIOR_SHA="a469bc7507ab4dc1b822cc4221fb40d6bee85beeb170b888495e7ea47c1a734e"
ACTUAL="f3452710e0748055f2738935a79a9ad3752800af"
SOURCE="DuoReader/SourcePolicy.swift"
PRE="e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae"
PRODUCT_MAP="d296a997818d90711658f827c8e5286ff69ccc0e2d836d9c79efdb0ebefd865f"
INITIAL_MAP="189477e4f1e5b7cadf82ea55c57d979706dee64a43390f980fbd2f4e8a520a5a"
FIXTURE="DuoReaderUITests/D06PermissionTests.swift"
CASE="DuoReaderUITests/D06PermissionTests/testRealOSLocationDenialAndSourceReopen"
TEST_SHA="5b140f7e574c2e401f5773d8485e593d712c361aab2df47f533912cf545661dd"
POST="9324e887d8a0fb4d4236ea953fbaf53b0915ba10c682a85c1223c4442b674d29"
FINAL_MAP="ea544483bf5d5fbac28beae4b94d18fa94326dac2343377ca98902588d83c1f5"
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return sha(json.dumps(x,sort_keys=True,separators=(",",":")).encode())
def need(ok,why):
    if not ok:raise RuntimeError(why)
def once(s,a,b):
    need(s.count(a)==1,"exact passive source anchor drift");return s.replace(a,b,1)
def instrument(raw):
    need(sha(raw)==PRE,"exact D06 and D07 product preimage")
    s=raw.decode()
    a='    private var locationRequest: CLLocationManager?\n'
    b=a+'''    #if targetEnvironment(simulator)
    private let d06AuditInstance = UUID().uuidString
    var d06PermissionAuditEnabled: Bool {
        ArchiveAudit.enabled && ProcessInfo.processInfo.arguments.contains("-d06PermissionAudit")
    }
    func d06PermissionState(system: String?, active: Bool) -> String {
        let auth: String
        switch manager.authorizationStatus {
        case .notDetermined: auth = "notDetermined"
        case .denied: auth = "denied"
        case .restricted: auth = "restricted"
        case .authorizedAlways, .authorizedWhenInUse: auth = "authorized"
        @unknown default: auth = "unknown"
        }
        let net = online.map { $0 ? "online" : "offline" } ?? "unknown"
        let mainland = shop?.uppercased() == "CHN" || SourcePolicy.valid(system) == "CN"
        return "auth=\\(auth);phase=\\(active);ready=\\(shopReady);net=\\(net);mainland=\\(mainland);country=\\(country != nil);checking=\\(checking);request=\\(locationRequest != nil);instance=\\(d06AuditInstance);session=\\(session);generation=\\(generation)"
    }
    func d06PermissionClosed() {
        guard d06PermissionAuditEnabled else { return }
        ArchiveAudit.record("D06_PERMISSION_CLOSE " + d06PermissionState(system: nil, active: false))
    }
    #endif
'''
    s=once(s,a,b)
    a='    private var directSources: [BookSource] {'
    b='''    @ViewBuilder private var sourceScopeRow: some View {
        let actual = Text("自动书源 · " + scope.rawValue).accessibilityIdentifier("scope-" + scope.rawValue)
        #if targetEnvironment(simulator)
        if locator.d06PermissionAuditEnabled {
            actual.accessibilityValue(locator.d06PermissionState(system: fallbackRegion, active: phase == .active))
        } else { actual }
        #else
        actual
        #endif
    }
'''+a
    s=once(s,a,b)
    s=once(s,'                Text("自动书源 · " + scope.rawValue).accessibilityIdentifier("scope-" + scope.rawValue)','                sourceScopeRow')
    a='            CollectionBack(title: "免费书源", close: closeStore, beforeClose: { locator.clear() })'
    b='''            CollectionBack(title: "免费书源", close: closeStore, beforeClose: {
                locator.clear()
                #if targetEnvironment(simulator)
                locator.d06PermissionClosed()
                #endif
            })'''
    s=once(s,a,b)
    return s.encode()
def reconstruct(root,ref,verify=True):
    root=Path(root).resolve();p=root/PRIOR
    blob=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+PRIOR],timeout=30)
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==sha(blob)==PRIOR_SHA,"prior exact actual source gate")
    spec=importlib.util.spec_from_file_location("d06_actual",p);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    _,old,base,m,g,first=prior.load(root,ref)
    g.git(root,"merge-base","--is-ancestor",ACTUAL,ref)
    initial,final=base.reconstruct(root,ref,fixture_bytes=False)
    need(len(initial)==len(final)==30 and canonical(initial)==INITIAL_MAP and canonical({n:sha(b) for n,b in final.items()})==PRODUCT_MAP,"exact previously compiled final30")
    need(FIXTURE not in final and g.blob(root,ref,FIXTURE,True) is None,"distinct new UI fixture")
    fixture=(root/DIR/"D06PermissionTests.swift").read_bytes()
    if verify:fixture=g.source_input(root,ref,DIR+"/D06PermissionTests.swift",TEST_SHA)
    final[SOURCE]=instrument(final[SOURCE]);initial[FIXTURE]=None;final[FIXTURE]=fixture
    if verify:
        need(sha(final[SOURCE])==POST and canonical({n:sha(b) for n,b in final.items()})==FINAL_MAP,"exact passive source+fixture map")
    need(len(final)==len(initial)==31,"exact thirty product plus one distinct test")
    return old,g,initial,final
def prepare(root,ref):
    old,g,initial,final=reconstruct(root,ref)
    class Overlay:
        def reconstruct(self,rr,rf):return initial,final
    old.prepare(root,ref,Overlay(),g)
    print("D06_PERMISSION_SOURCE_PREPARED",CASE,FINAL_MAP,flush=True)
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--ref",required=True);a=p.parse_args();prepare(Path.cwd(),a.ref)
