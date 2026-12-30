import Foundation

// Dormant synthetic picker-to-real fixture-store bridge. The owner of a
// production Files selection and descriptor capture is not implemented.
@MainActor
final class StrictPickerFixtureBridge {
    struct Request: Equatable {
        fileprivate let owner: UUID
        fileprivate let id: UUID
        fileprivate let format: PendingFixtureStore.Format
    }
    struct Selection: Equatable {
        fileprivate let request: Request
        fileprivate let nonce: UUID
        fileprivate let source: URL
    }
    enum Failure: Error { case refused }
    private enum Phase {
        case idle
        case waiting(Request)
        case presented(Request)
        case selected(Selection)
        case staging(Request)
    }
    private let owner = UUID()
    private let store: PendingFixtureStore
    private var phase: Phase = .idle
    private weak var controller: AnyObject?

    init(store: PendingFixtureStore) { self.store = store }

    func begin(_ format: PendingFixtureStore.Format) -> Request? {
        guard case .idle = phase else { return nil }
        let request = Request(owner: owner, id: UUID(), format: format)
        phase = .waiting(request)
        return request
    }

    func bind(_ request: Request, actualController: AnyObject) -> Bool {
        guard case .waiting(let current) = phase, current == request, request.owner == owner
        else { return false }
        controller = actualController
        phase = .presented(request)
        return true
    }

    private func matches(_ request: Request, _ actualController: AnyObject) -> Bool {
        guard case .presented(let current) = phase, current == request,
              request.owner == owner, let controller, controller === actualController
        else { return false }
        return true
    }

    // The valid actual callback consumes this presenter even on bad payload.
    // Wrong/stale controller never consumes the current owner.
    func selected(_ request: Request, actualController: AnyObject, urls: [URL]) -> Selection? {
        guard matches(request, actualController) else { return nil }
        controller = nil
        phase = .idle
        guard urls.count == 1, let url = urls.first, url.isFileURL,
              url.pathExtension.lowercased() == request.format.rawValue else { return nil }
        let selected = Selection(request: request, nonce: UUID(), source: url)
        phase = .selected(selected)
        return selected
    }

    func cancelled(_ request: Request, actualController: AnyObject) -> Bool {
        guard matches(request, actualController) else { return false }
        controller = nil
        phase = .idle
        return true
    }

    // For an unconsumed presentation only. An already-selected owner remains
    // distinct from the modal; this does not create a selection or stage.
    func dismissed(_ request: Request) {
        switch phase {
        case .waiting(let current), .presented(let current):
            guard current == request else { return }
            controller = nil
            phase = .idle
        default: break
        }
    }

    // Fixture capture closure is supplied by synthetic caller and checks
    // the exact selected source. Production descriptor ownership is missing.
    // Consume selection before fixture capture, even if capture/store fails.
    func stage(_ selected: Selection, capture: (URL) throws -> Data) throws -> PendingFixtureStore.Ticket {
        guard case .selected(let current) = phase, current == selected,
              selected.request.owner == owner else { throw Failure.refused }
        phase = .staging(current.request)
        defer { phase = .idle }
        let bytes = try capture(current.source)
        return try store.stage(request: current.request.id, format: current.request.format, bytes: bytes)
    }
}
