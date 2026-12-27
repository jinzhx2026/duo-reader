import Foundation

@main struct ExactIdentityChecks {
    typealias I = ChapterSuggestions.Identity
    typealias P = ChapterSuggestionPresentation
    static let text = "灯塔。地图。"
    static let full = P.Display(originalRanges:[NSRange(location:0,length:6)],
                               foreground:true,unobscured:true,landed:true)
    static let first = P.Display(originalRanges:[NSRange(location:0,length:3)],
                                foreground:true,unobscured:true,landed:true)
    static let last = P.Display(originalRanges:[NSRange(location:3,length:3)],
                               foreground:true,unobscured:true,landed:true)
    static func src(_ id:I) -> P.Source { .init(identity:id,text:text,subjects:[]) }
    static func check(_ old:I,_ new:I) {
        precondition(old != new && Set([old,new]).count == 2)
        precondition(old == I(edition:old.edition,chapter:old.chapter,revision:old.revision))
        var state=P()
        let a=src(old), b=src(new)
        precondition(!a.matches(b))
        let start=state.begin(a,display:first,arrival:.mount)!
        precondition(state.commit(start,current:a,display:first))
        let finish=state.begin(a,display:last,arrival:.forwardLanding)!
        precondition(state.commit(finish,current:a,display:last))
        let rows=state.rows(a,display:last)
        precondition(!rows.isEmpty && rows.allSatisfy{$0.identity == old})
        let oldEntry=rows[0]
        precondition(!oldEntry.isCurrent(in:text,identity:new,shown:IndexSet(integersIn:0..<6)))
        // Same text bytes + different source identity cannot retain old coverage.
        precondition(state.rows(b,display:last).isEmpty)
        state.regenerate(b,display:full)
        precondition(state.rows(b,display:full).isEmpty)
        // Fresh genuine coverage and new end event may offer under the new ID.
        let fresh=state.begin(b,display:first,arrival:.mount)!
        precondition(state.commit(fresh,current:b,display:first))
        let next=state.begin(b,display:last,arrival:.forwardLanding)!
        precondition(state.commit(next,current:b,display:last))
        precondition(!state.rows(b,display:last).isEmpty)
        state.ignore();precondition(state.rows(b,display:last).isEmpty)
        state.regenerate(b,display:last)
        precondition(state.rows(b,display:last).allSatisfy{$0.identity == new})
        precondition(!state.rows(b,display:last).isEmpty)
        // An in-flight ticket cannot cross exact identity.
        var stale=P()
        let ticket=stale.begin(a,display:full,arrival:.mount)!
        precondition(!stale.commit(ticket,current:b,display:full))
        precondition(!stale.commit(ticket,current:a,display:full))
        // Also protect direct pure Session users, not just presentation.
        var session=ChapterSuggestions.Session()
        let shown=IndexSet(integersIn:0..<6)
        session.offer(.explicitRequest,identity:old,text:text,shown:shown,subjects:[])
        precondition(!session.visible.isEmpty)
        session.refresh(identity:new,text:text,shown:shown)
        precondition(session.visible.isEmpty)
    }
    static func main() {
        let x="e\u{301}", y="é"
        precondition(x == y && !x.utf8.elementsEqual(y.utf8))
        check(I(edition:x,chapter:"same",revision:"same"),I(edition:y,chapter:"same",revision:"same"))
        check(I(edition:"same",chapter:x,revision:"same"),I(edition:"same",chapter:y,revision:"same"))
        check(I(edition:"same",chapter:"same",revision:x),I(edition:"same",chapter:"same",revision:y))
        print("E06_CHAPTER_EXACT_IDENTITY_HOST_OK")
    }
}
