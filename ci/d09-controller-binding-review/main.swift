import Foundation

// Fabricated Swift object identities only. These are not callbacks or evidence.
@main
enum Fixtures {
    @MainActor static func main() {
        let a = NSObject(), b = NSObject(), c = NSObject()
        let x = UUID(), y = UUID(), z = UUID()
        let positive = D09ControllerBinding()
        for (object, token, kind, ordinal) in [(a,x,D09ControllerBinding.Kind.selected,1),
                                                (b,y,.cancelled,2),(c,z,.cancelled,3)] {
            precondition(positive.bind(controller: object, presentation: token))
            precondition(positive.observe(controller: object,presentation: token,kind: kind,
                                          completionAvailable: true)
                         == .observed(.init(presentation: token, ordinal: ordinal, kind: kind)))
        }
        precondition(positive.structuralPrefixComplete)
        precondition(positive.observe(controller: c,presentation: z,kind: .cancelled,
                                      completionAvailable: false) == .blocked)
        precondition(!positive.structuralPrefixComplete)
        for (object, token, kind, available) in [(b,x,D09ControllerBinding.Kind.selected,true),
                                                 (a,y,.selected,true),(a,x,.cancelled,true),
                                                 (a,x,.selected,false)] {
            let guardOnly = D09ControllerBinding()
            precondition(guardOnly.bind(controller:a,presentation:x))
            precondition(guardOnly.observe(controller:object,presentation:token,kind:kind,
                                           completionAvailable:available) == .blocked)
            precondition(!guardOnly.bind(controller:c,presentation:z))
        }
        let overlap = D09ControllerBinding()
        precondition(overlap.bind(controller:a,presentation:x))
        precondition(!overlap.bind(controller:b,presentation:y))
        let replay = D09ControllerBinding()
        precondition(replay.bind(controller:a,presentation:x))
        _ = replay.observe(controller:a,presentation:x,kind:.selected,completionAvailable:true)
        precondition(!replay.bind(controller:a,presentation:x))
        let stale = D09ControllerBinding()
        var transient: NSObject? = NSObject()
        precondition(stale.bind(controller:transient!,presentation:x))
        transient = nil
        precondition(stale.observe(controller:a,presentation:x,kind:.selected,completionAvailable:true) == .blocked)
    }
}
