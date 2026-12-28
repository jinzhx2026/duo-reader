import Foundation

// Future Foundation-only fixture. These NSObject identities are fabricated,
// not actual UIDocumentPicker controllers or native evidence.
@main
enum Fixtures {
    @MainActor static func main() {
        let a = NSObject(), b = NSObject(), c = NSObject()
        let session = UUID(), wrong = UUID(), x = UUID(), y = UUID(), z = UUID()
        func fresh() -> D09ControllerOutcomeJournal {
            D09ControllerOutcomeJournal(binding: D09ControllerBinding(), expectedSession: session)
        }
        let journal = fresh()
        for (controller, token, kind, count, match) in [
            (a,x,D09ControllerBinding.Kind.selected,1,true),
            (b,y,.cancelled,0,false),(c,z,.cancelled,0,false)] {
            journal.bind(controller: controller, session: session, presentation: token)
            journal.observe(controller: controller, session: session, presentation: token,
                            kind: kind, count: count, matched: match, completionAvailable: true)
        }
        precondition(journal.structuralJournalComplete && journal.attempts.count == 6)
        journal.observe(controller: c, session: session, presentation: z, kind: .cancelled,
                        count: 0, matched: false, completionAvailable: false)
        precondition(journal.attempts.last?.guardOutcome == .callbackBlocked && !journal.structuralJournalComplete)

        let wrongController = fresh()
        wrongController.bind(controller: a, session: session, presentation: x)
        wrongController.observe(controller: b, session: session, presentation: x, kind: .selected,
                                count: 1, matched: true, completionAvailable: true)
        precondition(wrongController.attempts.last?.guardOutcome == .callbackBlocked && wrongController.failed)

        let wrongPresentation = fresh()
        wrongPresentation.bind(controller: a, session: session, presentation: x)
        wrongPresentation.observe(controller: a, session: session, presentation: y, kind: .selected,
                                  count: 1, matched: true, completionAvailable: true)
        precondition(wrongPresentation.attempts.last?.guardOutcome == .callbackBlocked)

        let wrongKind = fresh()
        wrongKind.bind(controller: a, session: session, presentation: x)
        wrongKind.observe(controller: a, session: session, presentation: x, kind: .cancelled,
                          count: 0, matched: false, completionAvailable: true)
        precondition(wrongKind.attempts.last?.guardOutcome == .callbackBlocked)

        let wrongSession = fresh()
        wrongSession.bind(controller: a, session: wrong, presentation: x)
        precondition(wrongSession.attempts.last?.guardOutcome == .notInvoked(.wrongSession))
        wrongSession.observe(controller: a, session: session, presentation: x, kind: .selected,
                             count: 1, matched: true, completionAvailable: true)
        precondition(wrongSession.attempts.last?.guardOutcome == .notInvoked(.priorFailure))

        let noToken = fresh()
        noToken.observe(controller: a, session: session, presentation: nil, kind: .selected,
                        count: 1, matched: true, completionAvailable: true)
        precondition(noToken.attempts.last?.guardOutcome == .notInvoked(.missingPresentation))

        let notComplete = fresh()
        notComplete.bind(controller: a, session: session, presentation: x)
        notComplete.observe(controller: a, session: session, presentation: x, kind: .selected,
                            count: 1, matched: false, completionAvailable: true)
        precondition(notComplete.attempts.last?.guardOutcome == .callbackObserved(.init(presentation: x, ordinal: 1, kind: .selected)))
        precondition(notComplete.attempts.last?.payloadValid == false && notComplete.failed)

        let overlap = fresh()
        overlap.bind(controller: a, session: session, presentation: x)
        overlap.bind(controller: b, session: session, presentation: y)
        precondition(overlap.attempts.last?.guardOutcome == .bindRejected)

        let stale = fresh()
        var dead: NSObject? = NSObject()
        stale.bind(controller: dead!, session: session, presentation: x)
        dead = nil
        stale.observe(controller: a, session: session, presentation: x, kind: .selected,
                      count: 1, matched: true, completionAvailable: true)
        precondition(stale.attempts.last?.guardOutcome == .callbackBlocked)

        let cap = fresh()
        for _ in 0..<13 {
            cap.observe(controller: a, session: nil, presentation: nil, kind: .selected,
                        count: 1, matched: true, completionAvailable: true)
        }
        precondition(cap.overflow && cap.attempts.count == 12 && !cap.structuralJournalComplete)
    }
}
