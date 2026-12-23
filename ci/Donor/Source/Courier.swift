import SwiftUI
@main struct Courier: App {
    var body: some Scene {
        WindowGroup {
            Text("OrbitCourier").onAppear {
                let url = URL.documentsDirectory.appendingPathComponent("OrbitHarbor.txt")
                try! "落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".write(to: url, atomically: true, encoding: .utf8)
            }
        }
    }
}
