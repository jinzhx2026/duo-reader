import UIKit

@MainActor
enum AtlasLaunchTrace {
    static func log(_ event: String) {
        guard let arm = ProcessInfo.processInfo.environment["ATLAS_ARM"] else { return }
        let pid = ProcessInfo.processInfo.processIdentifier
        let app: UIApplication? = event == "cold-init" ? nil : UIApplication.shared
        let windows = (app?.connectedScenes ?? []).compactMap { $0 as? UIWindowScene }.flatMap { scene in
            scene.windows.map { window in
                "scene=\(scene.activationState.rawValue),key=\(window.isKeyWindow),hidden=\(window.isHidden),frame=\(window.frame)"
            }
        }
        let row = "F04-APP \(Date().timeIntervalSince1970) \(arm) pid=\(pid) state=\(app?.applicationState.rawValue ?? -1) \(event) \(windows)\n"
        let file = URL.documentsDirectory.appendingPathComponent("atlas-launch-\(arm).txt")
        let data = Data(row.utf8)
        if let handle = try? FileHandle(forWritingTo: file) {
            defer { try? handle.close() }
            _ = try? handle.seekToEnd()
            try? handle.write(contentsOf: data)
        } else {
            try? data.write(to: file, options: .atomic)
        }
    }
}
