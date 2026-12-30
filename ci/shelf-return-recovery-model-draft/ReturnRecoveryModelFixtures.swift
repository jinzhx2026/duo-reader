import Foundation

@main struct ReturnRecoveryModelFixtures {
    @MainActor static func main() {
        typealias R = ReturnRecoveryModel
        let root = UUID(), book = UUID(), flight = UUID(), opening = UUID()
        let identity = R.Identity(root: root, generation: UUID(), opening: opening, book: book, flight: flight)
        let c = R.Checkpoint(monotonicStart: 100, wallStart: 1000, seatAt: 110,
                             finishAt: 120, courseWitness: UUID())
        let model = R(root: root)
        let mount = model.register(instance: UUID())!
        precondition(model.register(instance: UUID()) == nil)
        precondition(model.job == nil && model.begin(identity, mount: mount))
        precondition(model.phase == .awaitingCheckpoint && model.job == nil)
        let wrongFlight = R.Identity(root: root, generation: identity.generation, opening: opening, book: book, flight: UUID())
        precondition(model.capture(wrongFlight, mount: mount, checkpoint: c) == nil)
        let first = model.capture(identity, mount: mount, checkpoint: c)!
        precondition(model.capture(identity, mount: mount, checkpoint: c) == nil)
        precondition(!model.seat(first, observed: c, monotonic: 109, wall: 1009, tolerance: 0))
        model.interrupted(first)
        precondition(model.phase == .interrupted && model.job == nil)
        precondition(model.retry(wrongFlight, mount: mount, observed: c, monotonic: 109, wall: 1009, tolerance: 0) == nil)
        let second = model.retry(identity, mount: mount, observed: c, monotonic: 111, wall: 1011, tolerance: 0)!
        precondition(first != second && second.mount == first.mount)
        model.interrupted(first)
        precondition(!model.seat(first, observed: c, monotonic: 111, wall: 1011, tolerance: 0))
        precondition(model.job == second)
        precondition(!model.finishModel(second, observed: c, monotonic: 121, wall: 1021, tolerance: 0))
        precondition(model.seat(second, observed: c, monotonic: 111, wall: 1011, tolerance: 0))
        model.interrupted(second)
        let third = model.retry(identity, mount: mount, observed: c, monotonic: 119, wall: 1019, tolerance: 0)!
        precondition(model.phase == .seated && third != second)
        precondition(!model.finishModel(second, observed: c, monotonic: 120, wall: 1020, tolerance: 0))
        precondition(!model.finishModel(third, observed: c, monotonic: 119, wall: 1019, tolerance: 0))
        precondition(model.finishModel(third, observed: c, monotonic: 120, wall: 1020, tolerance: 0))
        precondition(!model.finishModel(third, observed: c, monotonic: 120, wall: 1020, tolerance: 0))

        func armed() -> (R, R.Mount, R.Job) {
            let m = R(root: root), mt = m.register(instance: UUID())!
            precondition(m.begin(identity, mount: mt))
            return (m, mt, m.capture(identity, mount: mt, checkpoint: c)!)
        }
        do {
            let (m, mt, t) = armed()
            m.unmount(mt)
            precondition(m.phase == .hold && m.register(instance: UUID()) == nil)
            m.interrupted(t)
            precondition(m.retry(identity, mount: mt, observed: c, monotonic: 110, wall: 1010, tolerance: 0) == nil)
        }
        do {
            let (m, mt, t) = armed()
            m.interrupted(t)
            m.checkpointLost(identity, mount: mt)
            precondition(m.phase == .hold)
            precondition(m.retry(identity, mount: mt, observed: c, monotonic: 111, wall: 1011, tolerance: 0) == nil)
        }
        do {
            let (m, mt, t) = armed()
            m.interrupted(t)
            let moved = R.Checkpoint(monotonicStart: 101, wallStart: 1001, seatAt: 111,
                                     finishAt: 121, courseWitness: c.courseWitness)
            precondition(m.retry(identity, mount: mt, observed: moved, monotonic: 111, wall: 1011, tolerance: 0) == nil)
            precondition(m.phase == .hold)
        }
        do {
            let (m, mt, t) = armed()
            m.interrupted(t)
            precondition(m.retry(identity, mount: mt, observed: c, monotonic: 111, wall: 1030, tolerance: 2) == nil)
            precondition(m.phase == .hold)
        }
        do {
            let (m, mt, t) = armed()
            m.interrupted(t)
            precondition(m.retry(identity, mount: mt, observed: c, monotonic: Int64.min, wall: 1011, tolerance: 0) == nil)
            precondition(m.phase == .hold)
        }
        print("DUO_RETURN_RECOVERY_ABSTRACT_MODEL_FIXTURE_OK")
    }
}
