import Foundation

@main struct Checks {
    static func main() {
        typealias P = ChapterSuggestionPresentation
        let id = ChapterSuggestions.Identity(edition: "book", chapter: "c1", revision: "digest")
        let src = P.Source(identity: id, text: "灯塔。潮汐。", subjects: ["潮汐"])
        func display(_ start: Int, _ length: Int, foreground: Bool = true, unobscured: Bool = true, landed: Bool = true) -> P.Display {
            .init(originalRanges: [NSRange(location: start, length: length)],
                  foreground: foreground, unobscured: unobscured, landed: landed)
        }
        let a = display(0, 3), b = display(3, 3)
        func visit(_ p: inout P, _ d: P.Display, _ arrival: P.Arrival) {
            let ticket = p.begin(src, display: d, arrival: arrival)!
            precondition(p.commit(ticket, current: src, display: d))
        }

        var p = P()
        visit(&p, a, .mount)
        precondition(p.rows(src, display: a).isEmpty)
        visit(&p, b, .forwardLanding)
        precondition(p.rows(src, display: b).map(\.quote) == ["潮汐。", "灯塔。"])
        p.ignore()
        visit(&p, a, .backward)
        visit(&p, b, .forwardLanding)
        precondition(p.rows(src, display: b).isEmpty)
        p.regenerate(src, display: b)
        precondition(p.rows(src, display: b).count == 2)
        p.dismiss()
        precondition(p.rows(src, display: b).isEmpty)

        for arrival: P.Arrival in [.mount, .seek, .reflow, .backward] {
            p = P()
            visit(&p, a, .mount)
            visit(&p, b, arrival)
            precondition(p.rows(src, display: b).isEmpty)
        }
        p = P()
        visit(&p, b, .mount)
        precondition(p.rows(src, display: b).isEmpty)
        p.regenerate(src, display: b)
        precondition(p.rows(src, display: b).map(\.quote) == ["潮汐。"])

        p = P()
        visit(&p, a, .mount)
        let stale = p.begin(src, display: b, arrival: .forwardLanding)!
        p.interrupt()
        precondition(!p.commit(stale, current: src, display: b))
        visit(&p, b, .forwardLanding)
        precondition(p.rows(src, display: b).isEmpty)

        p = P()
        visit(&p, a, .mount)
        let aborted = p.begin(src, display: b, arrival: .forwardLanding)!
        let next = p.begin(src, display: b, arrival: .forwardLanding)!
        precondition(!p.commit(aborted, current: src, display: b))
        precondition(p.commit(next, current: src, display: b))
        precondition(p.rows(src, display: b).isEmpty)

        p = P()
        visit(&p, a, .mount)
        let ticket = p.begin(src, display: b, arrival: .forwardLanding)!
        precondition(!p.commit(ticket, current: src, display: display(3, 2)))
        precondition(!p.commit(ticket, current: src, display: b))
        for d in [display(0, 3, foreground: false), display(0, 3, unobscured: false),
                  display(0, 3, landed: false), display(0, 0), display(-1, 3), display(3, Int.max)] {
            precondition(p.begin(src, display: d, arrival: .forwardLanding) == nil)
        }

        p = P()
        visit(&p, display(0, 2), .mount)
        visit(&p, display(4, 2), .forwardLanding)
        precondition(p.rows(src, display: b).isEmpty)
        p.regenerate(src, display: b)
        precondition(p.rows(src, display: b).isEmpty)

        // Equal length and even same caller-claimed identity must reset on byte change.
        p = P()
        visit(&p, a, .mount)
        visit(&p, b, .forwardLanding)
        let replaced = P.Source(identity: id, text: "灯塔。海风。", subjects: [])
        precondition(p.rows(replaced, display: b).isEmpty)
        p.regenerate(replaced, display: b)
        precondition(p.rows(replaced, display: b).isEmpty)
        precondition(p.rows(src, display: b).isEmpty)
        for other in [
            ChapterSuggestions.Identity(edition: "different", chapter: "c1", revision: "digest"),
            .init(edition: "book", chapter: "c2", revision: "digest"),
            .init(edition: "book", chapter: "c1", revision: "next"),
        ] {
            p = P()
            visit(&p, a, .mount); visit(&p, b, .forwardLanding)
            precondition(p.rows(.init(identity: other, text: src.text, subjects: []), display: b).isEmpty)
        }

        p = P()
        visit(&p, a, .mount); visit(&p, b, .forwardLanding)
        precondition(p.rows(src, display: display(3, 3, foreground: false)).isEmpty)
        precondition(p.rows(src, display: b).isEmpty)

        let unicode = P.Source(identity: id, text: "🙂。", subjects: [])
        precondition(p.begin(unicode, display: display(1, 2), arrival: .mount) == nil)
        print("chapter suggestion presentation checks passed")
    }
}
