import UIKit
import Foundation

// A disposable, non-product diagnostic. Never reads or writes user material.
@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    private var nonce: String?

    // Best-effort passive journal: bounded fixed files, no other argv,
    // no extra app state transitions and no readiness claim from these.
    private func observe(_ phase: String, _ fields: [String: Any] = [:]) {
        guard let home = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask).first else { return }
        let path = home.appendingPathComponent("duo-stage-" + phase + ".json")
        guard !FileManager.default.fileExists(atPath: path.path) else { return }
        let row: [String: Any] = ["version": "DUO-BOOT-STAGES-1", "phase": phase,
            "pid": ProcessInfo.processInfo.processIdentifier,
            "bundle": Bundle.main.bundleIdentifier ?? "",
            "epoch": Date().timeIntervalSince1970, "uptime": ProcessInfo.processInfo.systemUptime,
            "fields": fields]
        do {
            let data = try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
            try data.write(to: path, options: [.atomic])
        } catch { /* passive journal failure never changes the old gate */ }
    }
    func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        observe("did-finish-enter")
        let args = ProcessInfo.processInfo.arguments
        let flags = args.indices.filter { args[$0] == "--duo-boot-probe-nonce" }
        if flags.count == 1, let i = flags.first, i + 1 == args.count - 1 {
            let candidate = args[i + 1]
            if candidate.range(of: "^[0-9a-f]{32}$", options: .regularExpression) != nil { nonce = candidate }
        }
        // Do not relax the original parser. Report only metadata about the
        // diagnostic flag and following candidate, never other arguments.
        var flagIndex: Int? = nil
        var trailingCount: Int? = nil
        var shapedCandidate: String? = nil
        if flags.count == 1, let i = flags.first {
            flagIndex = i
            if i + 1 < args.count {
                trailingCount = args.count - i - 2
                let candidate = args[i + 1]
                if candidate.range(of: "^[0-9a-f]{32}$", options: .regularExpression) != nil { shapedCandidate = candidate }
            }
        }
        observe("arguments-observed", ["argCount": args.count, "flagCount": flags.count,
            "flagIndex": flagIndex.map { $0 as Any } ?? NSNull(), "trailingCount": trailingCount.map { $0 as Any } ?? NSNull(),
            "shapedCandidate": shapedCandidate.map { $0 as Any } ?? NSNull(), "acceptedNonce": nonce.map { $0 as Any } ?? NSNull()])
        let w = UIWindow(frame: UIScreen.main.bounds)
        w.rootViewController = UIViewController()
        w.rootViewController?.view.backgroundColor = .systemBackground
        w.makeKeyAndVisible()
        window = w
        observe("did-finish-return")
        return true
    }
    func applicationDidBecomeActive(_ application: UIApplication) {
        let observedState = application.applicationState
        let state: String
        switch observedState {
        case .active: state = "active"
        case .inactive: state = "inactive"
        case .background: state = "background"
        @unknown default: state = "unknown"
        }
        observe("active-enter", ["state": state, "noncePresent": nonce != nil,
            "bundleMatches": Bundle.main.bundleIdentifier == "com.jin.duobootcapabilityprobe"])
        guard observedState == .active, let nonce,
              Bundle.main.bundleIdentifier == "com.jin.duobootcapabilityprobe" else { return }
        observe("active-guard-passed")
        let home = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask).first!
        let path = home.appendingPathComponent("duo-boot-probe-foreground.json")
        guard !FileManager.default.fileExists(atPath: path.path) else { return }
        let marker: [String: Any] = ["version": "DUO-BOOT-PROBE-1", "bundle": "com.jin.duobootcapabilityprobe",
            "nonce": nonce, "pid": ProcessInfo.processInfo.processIdentifier, "state": "active"]
        do {
            let data = try JSONSerialization.data(withJSONObject: marker, options: [.sortedKeys])
            try data.write(to: path, options: [.atomic])
            observe("marker-write-return", ["result": "succeeded"])
        } catch { observe("marker-write-return", ["result": "failed"]) }
    }
}
