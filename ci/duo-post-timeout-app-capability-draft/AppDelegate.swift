import UIKit
import Foundation

// A disposable, non-product diagnostic. Never reads or writes user material.
@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    private var nonce: String?
    func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let args = ProcessInfo.processInfo.arguments
        let flags = args.indices.filter { args[$0] == "--duo-boot-probe-nonce" }
        if flags.count == 1, let i = flags.first, i + 1 == args.count - 1 {
            let candidate = args[i + 1]
            if candidate.range(of: "^[0-9a-f]{32}$", options: .regularExpression) != nil { nonce = candidate }
        }
        let w = UIWindow(frame: UIScreen.main.bounds)
        w.rootViewController = UIViewController()
        w.rootViewController?.view.backgroundColor = .systemBackground
        w.makeKeyAndVisible()
        window = w
        return true
    }
    func applicationDidBecomeActive(_ application: UIApplication) {
        guard application.applicationState == .active, let nonce,
              Bundle.main.bundleIdentifier == "com.jin.duobootcapabilityprobe" else { return }
        let home = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask).first!
        let path = home.appendingPathComponent("duo-boot-probe-foreground.json")
        guard !FileManager.default.fileExists(atPath: path.path) else { return }
        let marker: [String: Any] = ["version": "DUO-BOOT-PROBE-1", "bundle": "com.jin.duobootcapabilityprobe",
            "nonce": nonce, "pid": ProcessInfo.processInfo.processIdentifier, "state": "active"]
        do {
            let data = try JSONSerialization.data(withJSONObject: marker, options: [.sortedKeys])
            try data.write(to: path, options: [.atomic])
        } catch { /* fail closed: no valid marker */ }
    }
}
