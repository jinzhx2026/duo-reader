import Foundation

/// Standalone model only. IDs and clock samples are synthetic values, not
/// proof of a real mounted view, visual phase, writer, or persistence.
@MainActor final class ReturnRecoveryModel {
    struct Identity: Equatable {
        let root: UUID, generation: UUID, opening: UUID, book: UUID, flight: UUID?
    }
    struct Mount: Equatable { let instance: UUID, epoch: UUID }
    struct Job: Equatable { let identity: Identity, mount: Mount, attempt: UUID }
    struct Checkpoint: Equatable {
        let monotonicStart: Int64, wallStart: Int64
        let seatAt: Int64, finishAt: Int64
        let courseWitness: UUID
    }
    enum Phase: Equatable { case idle, awaitingCheckpoint, returning, seated, interrupted, hold, completed }
    private let root: UUID
    private var registered: Mount?
    private var identity: Identity?
    private var boundMount: Mount?
    private var checkpoint: Checkpoint?
    private var wasSeated = false
    private(set) var job: Job?
    private(set) var phase: Phase = .idle

    init(root: UUID) { self.root = root }

    // Root-designated registration; never replace an active instance. A new
    // registration after loss cannot inherit the previous checkpoint.
    func register(instance: UUID) -> Mount? {
        guard phase == .idle, registered == nil else { return nil }
        let mount = Mount(instance: instance, epoch: UUID())
        registered = mount
        return mount
    }
    func unmount(_ mount: Mount) {
        guard registered == mount else { return }
        registered = nil
        if boundMount == mount && phase != .completed {
            phase = .hold
            job = nil
        }
    }

    // This abstract event follows verified root onSeated, not Book.id alone.
    func begin(_ selection: Identity, mount: Mount) -> Bool {
        guard phase == .idle, selection.root == root, registered == mount else { return false }
        identity = selection
        boundMount = mount
        phase = .awaitingCheckpoint
        return true
    }
    // Publish task identity only after actual mount/checkpoint acknowledgement.
    // A task arriving before acknowledgement has no Job and no cleanup rights.
    func capture(_ selection: Identity, mount: Mount, checkpoint c: Checkpoint) -> Job? {
        guard phase == .awaitingCheckpoint, selection == identity,
              mount == registered, mount == boundMount,
              c.monotonicStart <= c.seatAt, c.seatAt < c.finishAt else { return nil }
        checkpoint = c
        return issue(selection, mount: mount)
    }
    private func issue(_ selection: Identity, mount: Mount) -> Job {
        let next = Job(identity: selection, mount: mount, attempt: UUID())
        job = next
        phase = wasSeated ? .seated : .returning
        return next
    }

    private func current(_ task: Job) -> Bool {
        job == task && identity == task.identity && registered == task.mount &&
        boundMount == task.mount && (phase == .returning || phase == .seated)
    }
    private func validClock(_ c: Checkpoint, monotonic: Int64, wall: Int64,
                            tolerance: Int64) -> Bool {
        let (m, mo) = monotonic.subtractingReportingOverflow(c.monotonicStart)
        let (w, wo) = wall.subtractingReportingOverflow(c.wallStart)
        let (d, overflow) = m.subtractingReportingOverflow(w)
        return !mo && !wo && !overflow && m >= 0 && w >= 0 &&
            tolerance >= 0 && d >= -tolerance && d <= tolerance
    }
    func interrupted(_ task: Job) {
        guard current(task) else { return }
        job = nil
        phase = .interrupted
    }
    func checkpointLost(_ selection: Identity, mount: Mount) {
        guard identity == selection, boundMount == mount, registered == mount,
              phase != .completed else { return }
        phase = .hold
        checkpoint = nil
        job = nil
    }

    // Explicit visible retry request only. Exact original checkpoint is
    // mandatory; elapsed absolute deadlines are never reissued or extended.
    func retry(_ selection: Identity, mount: Mount, observed c: Checkpoint,
               monotonic: Int64, wall: Int64, tolerance: Int64) -> Job? {
        guard phase == .interrupted, identity == selection,
              registered == mount, boundMount == mount else { return nil }
        guard c == checkpoint, validClock(c, monotonic: monotonic, wall: wall, tolerance: tolerance) else {
            phase = .hold
            job = nil
            return nil
        }
        return issue(selection, mount: mount)
    }
    func seat(_ task: Job, observed c: Checkpoint, monotonic: Int64, wall: Int64,
              tolerance: Int64) -> Bool {
        guard current(task), phase == .returning else { return false }
        guard c == checkpoint, validClock(c, monotonic: monotonic, wall: wall, tolerance: tolerance) else {
            phase = .hold
            job = nil
            return false
        }
        guard monotonic >= c.seatAt else { return false }
        wasSeated = true
        phase = .seated
        return true
    }
    // No visual callback, cleanup, or release here: only model completion.
    func finishModel(_ task: Job, observed c: Checkpoint, monotonic: Int64, wall: Int64,
                     tolerance: Int64) -> Bool {
        guard current(task), phase == .seated else { return false }
        guard c == checkpoint, validClock(c, monotonic: monotonic, wall: wall, tolerance: tolerance) else {
            phase = .hold
            job = nil
            return false
        }
        guard monotonic >= c.finishAt else { return false }
        phase = .completed
        job = nil
        return true
    }
}
