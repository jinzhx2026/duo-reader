import SwiftUI
import CoreMotion

// Monotonic seconds. A callback belongs to the binding that started it.
struct MotionGate {
    private(set) var generation = 0
    private var boundAt = Double.infinity
    private var last = -Double.infinity

    mutating func change(at time: Double, bound: Bool) {
        generation += 1
        boundAt = bound ? time : .infinity
        last = -.infinity
    }

    mutating func accept(_ stamp: Double, now: Double, token: Int) -> Bool {
        guard generation == token, stamp.isFinite, now.isFinite,
              stamp >= boundAt, stamp > last, stamp <= now, now - stamp <= 0.2 else { return false }
        last = stamp
        return true
    }

    static func check() {
        var g = MotionGate()
        precondition(!g.accept(1, now: 1, token: 0))
        g.change(at: 2, bound: true)
        precondition(g.accept(2, now: 2.01, token: 1))
        precondition(!g.accept(2, now: 2.02, token: 1))
        precondition(!g.accept(2.1, now: 2.4, token: 1))
        precondition(!g.accept(3, now: 2.5, token: 1))
        g.change(at: 3, bound: true)
        precondition(!g.accept(3, now: 3, token: 1))
        precondition(!g.accept(2.99, now: 3, token: 2))
        precondition(g.accept(3, now: 3, token: 2))
        g.change(at: 4, bound: false)
        precondition(!g.accept(4, now: 4, token: 3))
    }
}

final class BodyProbe: UIView {
    let manager = CMMotionManager()
    var gate = MotionGate()
    var now: Double { ProcessInfo.processInfo.systemUptime }

    override func didMoveToWindow() {
        super.didMoveToWindow()
        manager.stopDeviceMotionUpdates()
        manager.deviceMotionBody = nil
        gate.change(at: now, bound: false)
        guard window?.windowScene != nil else { return }
        MotionGate.check()
        manager.deviceMotionBody = self
        let bound = manager.deviceMotionBody != nil
        gate.change(at: now, bound: bound)
        let token = gate.generation
        let available = manager.isDeviceMotionAvailable
        if bound && available { manager.startDeviceMotionUpdates() }
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) { [weak self] in
            guard let self, self.gate.generation == token else { return }
            var valid = false
            if let m = self.manager.deviceMotion, self.manager.deviceMotionBody != nil {
                let g = m.gravity
                valid = [g.x, g.y, g.z].allSatisfy { $0.isFinite }
                    && self.gate.accept(m.timestamp, now: self.now, token: token)
            }
            self.manager.stopDeviceMotionUpdates()
            self.manager.deviceMotionBody = nil
            self.gate.change(at: self.now, bound: false)
            let cleared = self.manager.deviceMotionBody == nil
            let result = "gate=passed viewBound=\(bound) available=\(available) fresh=\(valid) cleared=\(cleared)"
            try! result.write(to: URL.documentsDirectory.appending(path: "result.txt"),
                              atomically: true, encoding: .utf8)
        }
    }
}

struct ProbeView: UIViewRepresentable {
    func makeUIView(context: Context) -> BodyProbe { BodyProbe() }
    func updateUIView(_ view: BodyProbe, context: Context) {}
}

@main struct MotionProbe: App {
    var body: some Scene {
        WindowGroup {
            ProbeView().onHingeChange { _, context in
                if let hinge = context.hinge {
                    print(hinge.status, hinge.angle.degrees)
                }
            }
        }
    }
}
