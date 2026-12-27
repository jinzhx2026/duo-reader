import Foundation

@main struct OldAliasObservation {
    typealias I = ChapterSuggestions.Identity
    typealias P = ChapterSuggestionPresentation
    static func main() {
        let x="e\u{301}", y="é", text="灯塔。地图。"
        precondition(x == y && !x.utf8.elementsEqual(y.utf8))
        let first=P.Display(originalRanges:[NSRange(location:0,length:3)],foreground:true,unobscured:true,landed:true)
        let last=P.Display(originalRanges:[NSRange(location:3,length:3)],foreground:true,unobscured:true,landed:true)
        let full=P.Display(originalRanges:[NSRange(location:0,length:6)],foreground:true,unobscured:true,landed:true)
        let pairs=[
            (I(edition:x,chapter:"same",revision:"same"),I(edition:y,chapter:"same",revision:"same")),
            (I(edition:"same",chapter:x,revision:"same"),I(edition:"same",chapter:y,revision:"same")),
            (I(edition:"same",chapter:"same",revision:x),I(edition:"same",chapter:"same",revision:y))
        ]
        for (old,new) in pairs {
            precondition(old == new && Set([old,new]).count == 1)
            let a=P.Source(identity:old,text:text,subjects:[])
            let b=P.Source(identity:new,text:text,subjects:[])
            precondition(a.matches(b))
            var stale=P()
            let pending=stale.begin(a,display:full,arrival:.mount)!
            precondition(stale.commit(pending,current:b,display:full))
            var presentation=P()
            let start=presentation.begin(a,display:first,arrival:.mount)!
            precondition(presentation.commit(start,current:a,display:first))
            let finish=presentation.begin(a,display:last,arrival:.forwardLanding)!
            precondition(presentation.commit(finish,current:a,display:last))
            let rows=presentation.rows(a,display:last)
            precondition(!rows.isEmpty)
            precondition(!presentation.rows(b,display:last).isEmpty)
            precondition(rows[0].isCurrent(in:text,identity:new,shown:IndexSet(integersIn:0..<6)))
        }
        print("E06_OLD_CANONICAL_IDENTITY_ALIAS_OBSERVED")
    }
}
