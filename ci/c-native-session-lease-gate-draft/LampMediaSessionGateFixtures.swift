import Foundation

@MainActor private final class FakeSession: LampMediaSessionBackend {
    enum Call: Equatable { case configure, activate, deactivate }
    enum Fault: Error { case injected }

    private(set) var calls: [Call] = []
    var failAt: Call?
    var observe: ((Call) -> Void)?
    private func perform(_ call: Call) throws {
        calls.append(call)
        observe?(call)
        if failAt == call { throw Fault.injected }
    }
    func configurePlaybackSpokenAudio() throws { try perform(.configure) }
    func activate() throws { try perform(.activate) }
    func deactivateNotifyingOthers() throws { try perform(.deactivate) }
}

@main struct LampMediaSessionGateFixtures {
    @MainActor static func main() {
        let a = UUID(), b = UUID()
        let backend = FakeSession()
        let gate = LampMediaSessionGate(backend: backend)
        precondition(gate.phase == .idle && gate.current == nil)
        backend.observe = { call in
            if call == .configure || call == .activate {
                precondition(gate.phase == .acquiring)
                precondition(gate.beginExplicit(owner: b) == .refused)
                let pending = gate.current!
                precondition(!gate.isCurrent(pending))
                precondition(gate.close(pending) == .stale)
            }
        }
        guard case .acquired(let first) = gate.beginExplicit(owner: a)
        else { preconditionFailure("first lease") }
        backend.observe = nil
        precondition(backend.calls == [.configure, .activate])
        precondition(gate.isCurrent(first))
        precondition(gate.beginExplicit(owner: a) == .refused)
        precondition(gate.beginExplicit(owner: b) == .refused)
        precondition(backend.calls == [.configure, .activate])

        let otherBackend = FakeSession()
        let other = LampMediaSessionGate(backend: otherBackend)
        guard case .acquired(let foreign) = other.beginExplicit(owner: a)
        else { preconditionFailure("foreign lease") }
        precondition(!gate.isCurrent(foreign))
        precondition(gate.close(foreign) == .stale)
        precondition(backend.calls == [.configure, .activate])
        backend.observe = { call in
            if call == .deactivate {
                precondition(gate.phase == .releasing)
                precondition(!gate.isCurrent(first))
                precondition(gate.close(first) == .stale)
                precondition(gate.beginExplicit(owner: b) == .refused)
            }
        }
        precondition(gate.close(first) == .released)
        backend.observe = nil
        precondition(gate.current == nil && gate.phase == .idle)
        precondition(gate.close(first) == .stale)
        guard case .acquired(let second) = gate.beginExplicit(owner: b)
        else { preconditionFailure("second lease") }
        precondition(first != second && gate.isCurrent(second))
        precondition(gate.close(first) == .stale)
        precondition(!gate.isCurrent(first))
        precondition(backend.calls == [.configure, .activate, .deactivate, .configure, .activate])
        precondition(gate.close(second) == .released)
        precondition(backend.calls == [.configure, .activate, .deactivate, .configure, .activate, .deactivate])

        for fault in [FakeSession.Call.configure, .activate] {
            let f = FakeSession()
            f.failAt = fault
            let blocked = LampMediaSessionGate(backend: f)
            precondition(blocked.beginExplicit(owner: a) == .held)
            precondition(blocked.phase == .hold && blocked.current != nil)
            let held = blocked.current!
            precondition(!blocked.isCurrent(held))
            precondition(blocked.close(held) == .stale)
            precondition(blocked.beginExplicit(owner: b) == .refused)
            precondition(f.calls == (fault == .configure ? [.configure] : [.configure, .activate]))
        }

        let f = FakeSession()
        let blocked = LampMediaSessionGate(backend: f)
        guard case .acquired(let held) = blocked.beginExplicit(owner: a)
        else { preconditionFailure("deactivation fault lease") }
        f.failAt = .deactivate
        precondition(blocked.close(held) == .held)
        precondition(blocked.phase == .hold && blocked.current == held)
        precondition(blocked.close(held) == .stale)
        precondition(blocked.beginExplicit(owner: b) == .refused)
        precondition(!blocked.isCurrent(held))
        precondition(f.calls == [.configure, .activate, .deactivate])
        print("DUO_LAMP_MEDIA_GATE_BACKEND_FIXTURE_OK")
    }
}
