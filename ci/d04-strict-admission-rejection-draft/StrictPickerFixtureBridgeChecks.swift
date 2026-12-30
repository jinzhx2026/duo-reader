import Foundation
import Glibc

@main
struct StrictPickerFixtureBridgeChecks {
    @MainActor static func main() throws {
        func need(_ x: Bool) { if !x { fatalError("synthetic picker fixture") } }
        func refused(_ f: () throws -> Void) {
            do { try f(); fatalError("unexpected stage") }
            catch StrictPickerFixtureBridge.Failure.refused {}
            catch { fatalError("unexpected refusal") }
        }
        var template = Array((NSTemporaryDirectory()+"duo-picker-pending-XXXXXX").utf8CString)
        let p = template.withUnsafeMutableBufferPointer { b -> String? in
            guard let base = b.baseAddress, let p = mkdtemp(base) else { return nil }
            return String(cString:p)
        }
        guard let p else { throw StrictPickerFixtureBridge.Failure.refused }
        let root=URL(fileURLWithPath:p,isDirectory:true)
        defer { try? FileManager.default.removeItem(at:root) }
        let fd=p.withCString { open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC) }
        need(fd>=0)
        defer { _=Glibc.close(fd) }
        let store=try PendingFixtureStore(ownedSyntheticParent:fd)
        let bridge=StrictPickerFixtureBridge(store:store)
        let other=StrictPickerFixtureBridge(store:store)
        let url=root.appendingPathComponent("synthetic.epub")
        let data=Data("synthetic chosen bytes".utf8)
        let sourceFD="synthetic.epub".withCString {
            openat(fd,$0,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0o600)
        }
        need(sourceFD>=0)
        need(data.withUnsafeBytes { Glibc.write(sourceFD,$0.baseAddress,$0.count) } == data.count)
        _=Glibc.close(sourceFD)
        let pending=root.appendingPathComponent("AdmissionPending")
        func count() throws ->Int { try FileManager.default.contentsOfDirectory(atPath:pending.path).count }
        var captures=0
        func capture(_ selected:URL)throws->Data {
            captures+=1
            need(selected==url)
            need(bridge.begin(.epub)==nil) // synchronous reentry while staging
            return try Data(contentsOf:selected)
        }
        let ctrl=NSObject(), wrong=NSObject()
        let old=bridge.begin(.epub)!
        need(bridge.bind(old,actualController:ctrl))
        bridge.dismissed(old)
        need(bridge.selected(old,actualController:ctrl,urls:[url])==nil)

        let now=bridge.begin(.epub)!
        let foreign=other.begin(.epub)!
        need(bridge.bind(now,actualController:ctrl))
        need(!bridge.bind(now,actualController:ctrl))
        need(bridge.selected(foreign,actualController:ctrl,urls:[url])==nil)
        need(bridge.selected(now,actualController:wrong,urls:[url])==nil)
        need(!bridge.cancelled(old,actualController:ctrl))
        let selected=bridge.selected(now,actualController:ctrl,urls:[url])!
        need(bridge.selected(now,actualController:ctrl,urls:[url])==nil)
        bridge.dismissed(now) // selected owner survives presentation dismissal
        refused { _=try other.stage(selected,capture:capture) }
        let ticket=try bridge.stage(selected,capture:capture)
        need(captures==1 && store.retainedObservation(ticket))
        let after=try Data(contentsOf:url), one=try count()
        need(after==data && one==1)
        refused { _=try bridge.stage(selected,capture:capture) }
        need(captures==1)

        let bad=bridge.begin(.epub)!
        need(bridge.bind(bad,actualController:ctrl))
        need(bridge.selected(bad,actualController:ctrl,urls:[url,url])==nil)
        need(bridge.selected(bad,actualController:ctrl,urls:[url])==nil)
        let wrongFormat=bridge.begin(.docx)!
        need(bridge.bind(wrongFormat,actualController:ctrl))
        need(bridge.selected(wrongFormat,actualController:ctrl,urls:[url])==nil)

        let cancelled=bridge.begin(.epub)!
        need(bridge.bind(cancelled,actualController:ctrl))
        need(bridge.cancelled(cancelled,actualController:ctrl))
        need(bridge.selected(cancelled,actualController:ctrl,urls:[url])==nil)

        let lost=bridge.begin(.epub)!
        var disappearing:NSObject?=NSObject()
        need(bridge.bind(lost,actualController:disappearing!))
        disappearing=nil
        need(bridge.selected(lost,actualController:wrong,urls:[url])==nil)
        bridge.dismissed(lost)

        let failing=bridge.begin(.epub)!
        need(bridge.bind(failing,actualController:ctrl))
        let failingSelection=bridge.selected(failing,actualController:ctrl,urls:[url])!
        refused { _=try bridge.stage(failingSelection) { _ in throw StrictPickerFixtureBridge.Failure.refused } }
        refused { _=try bridge.stage(failingSelection,capture:capture) }
        let finalCount=try count()
        need(captures==1 && finalCount==1)
        print("D04 STRICT PICKER SYNTHETIC REAL STORE FIXTURE OK")
    }
}
