import Foundation

@main struct ExactBoundaryChecks {
    typealias P = ChapterSuggestionPresentation
    static let id = ChapterSuggestions.Identity(edition:"book",chapter:"c1",revision:"same-claim")
    static func display(_ ranges: [NSRange]) -> P.Display {
        .init(originalRanges:ranges,foreground:true,unobscured:true,landed:true)
    }
    static func d(_ start:Int,_ length:Int) -> P.Display {
        display([NSRange(location:start,length:length)])
    }
    static func exercise(_ character:String,_ units:Int) {
        let source=P.Source(identity:id,text:character+"。",subjects:[])
        precondition(character.count==1 && character.utf16.count==units)
        precondition(source.text.utf16.count==units+1)
        var state=P()
        // Every interior UTF-16 coordinate, including valid scalar boundaries
        // inside a combining, flag, modifier or ZWJ grapheme, is forbidden.
        for offset in 1..<units {
            for invalid in [d(0,offset),d(offset,units-offset),d(offset,units+1-offset),
                            display([NSRange(location:0,length:offset),
                                     NSRange(location:offset,length:units-offset)])] {
                precondition(state.begin(source,display:invalid,arrival:.mount)==nil)
                state.regenerate(source,display:invalid)
                precondition(state.rows(source,display:d(0,units+1)).isEmpty)
            }
        }
        for invalid in [d(-1,1),d(0,-1),d(0,0),d(Int.max,1),d(NSNotFound,1),
                        d(1,Int.max),d(0,Int.min),d(units+1,1),
                        d(0,units+2),display([])] {
            precondition(state.begin(source,display:invalid,arrival:.mount)==nil)
        }
        // A partial *sentence* but whole grapheme is valid evidence; an
        // incomplete sentence is not an extract until punctuation is covered.
        let first=state.begin(source,display:d(0,units),arrival:.mount)!
        precondition(state.commit(first,current:source,display:d(0,units)))
        state.regenerate(source,display:d(0,units))
        precondition(state.rows(source,display:d(0,units)).isEmpty)
        let last=state.begin(source,display:d(units,1),arrival:.forwardLanding)!
        precondition(state.commit(last,current:source,display:d(units,1)))
        let entries=state.rows(source,display:d(units,1))
        precondition(entries.count==1 && entries[0].quote.utf8.elementsEqual(source.text.utf8))
        // Invalid displayed geometry cannot retain old suggestions.
        precondition(state.rows(source,display:d(1,units)).isEmpty)
        precondition(state.rows(source,display:d(0,units+1)).isEmpty)
        state.regenerate(source,display:d(0,units+1))
        precondition(state.rows(source,display:d(0,units+1)).count==1)

        var merged=P()
        let twoRanges=display([NSRange(location:0,length:units),NSRange(location:units,length:1)])
        let combined=merged.begin(source,display:twoRanges,arrival:.mount)!
        precondition(merged.commit(combined,current:source,display:twoRanges))
        merged.regenerate(source,display:twoRanges)
        precondition(merged.rows(source,display:twoRanges).count==1)
        var stale=P()
        let ticket=stale.begin(source,display:d(0,units+1),arrival:.mount)!
        precondition(!stale.commit(ticket,current:source,display:d(1,units)))
        precondition(!stale.commit(ticket,current:source,display:d(0,units+1)))
    }
    static func main() {
        exercise("🙂",2)                 // surrogate pair (actual failed fixture)
        exercise("e\u{301}",2)          // combining scalar
        exercise("👩‍💻",5)              // emoji ZWJ sequence
        exercise("🇨🇳",4)               // two regional indicators
        exercise("👍🏽",4)               // emoji modifier

        // Same canonical String equality is insufficient: exact source UTF-8
        // changes reset all previously displayed coverage and offers.
        let old=P.Source(identity:id,text:"e\u{301}。",subjects:[])
        let new=P.Source(identity:id,text:"é。",subjects:[])
        precondition(old.text==new.text && !old.text.utf8.elementsEqual(new.text.utf8))
        var state=P()
        let ticket=state.begin(old,display:d(0,3),arrival:.mount)!
        precondition(state.commit(ticket,current:old,display:d(0,3)))
        state.regenerate(old,display:d(0,3))
        precondition(state.rows(old,display:d(0,3)).count==1)
        precondition(state.rows(new,display:d(0,2)).isEmpty)
        state.regenerate(new,display:d(0,2))
        precondition(state.rows(new,display:d(0,2)).isEmpty)
        let fresh=state.begin(new,display:d(0,2),arrival:.mount)!
        precondition(state.commit(fresh,current:new,display:d(0,2)))
        state.regenerate(new,display:d(0,2))
        precondition(state.rows(new,display:d(0,2)).first?.quote.utf8.elementsEqual(new.text.utf8)==true)
        print("exact UTF-16 grapheme boundary checks passed")
    }
}
