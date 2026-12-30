import Foundation

// Dormant value admission/intent only. No writer, raw-store admission,
// root ticket issuer, scene authorization, UI callback or source capture.
// Caller must independently obtain BOTH opening and live observations
// from the real authoritative root under its actual one-use owner ticket.
enum ExistingNoteEditorIntent {
    struct Span:Equatable {
        let lower:Int
        let upper:Int
    }
    struct Current {
        let owner:UUID
        let generation:UInt64
        let key:String
        let page:Int
        let sourceIdentity:Data
        let sourceText:String
        let sourceRevision:String?
        let note:ReadingAnnotation
    }
    struct Opened {
        fileprivate let current:Current
        let sourceSpan:Span
        var exactQuote:String { current.note.quote }
    }
    enum QuoteChoice {
        case retainOpened
        // A UI event must explicitly select this exact original UTF8 range;
        // never derive selection from the displayed first sentence/topic.
        case explicitSourceSpan(Span)
    }
    struct PersonalFields:Equatable {
        let text:String
        let important:Bool
    }
    enum Proposal {
        case unchanged
        // Preserve exact old quote, subject, evidenceTerms and capturedRevision
        // including nil vs empty, via future field-intent writer. Never use
        // stock annotate (which recalculates metadata) for this operation.
        case personalOnly(expected:ReadingAnnotation, fields:PersonalFields)
        // Distinct explicit source selection. This is NOT current writer
        // admission; replacement provenance must not be inherited/promoted.
        // A future owner must decide whether this route is supported.
        case explicitQuote(expected:ReadingAnnotation, replacement:ReadingAnnotation, span:Span)
    }
    enum Rejection:Error,Equatable {
        case invalidContext, staleContext, staleNote, invalidOldQuote, invalidSelection, deletionRequiresExplicitAction
    }

    static func begin(_ current:Current)->Result<Opened,Rejection> {
        guard valid(current) else { return .failure(.invalidContext) }
        guard let span=uniqueLiteral(current.note.quote,in:current.sourceText) else { return .failure(.invalidOldQuote) }
        return .success(Opened(current:current,sourceSpan:span))
    }

    static func propose(_ opened:Opened, live:Current, choice:QuoteChoice,
                        text:String, important:Bool)->Result<Proposal,Rejection> {
        let before=opened.current
        guard valid(live),before.owner==live.owner,before.generation==live.generation,
              exact(before.key,live.key),before.page==live.page,
              before.sourceIdentity==live.sourceIdentity,exact(before.sourceText,live.sourceText),
              optionalExact(before.sourceRevision,live.sourceRevision)
        else { return .failure(.staleContext) }
        guard noteExact(before.note,live.note) else { return .failure(.staleNote) }
        guard uniqueLiteral(live.note.quote,in:live.sourceText)==opened.sourceSpan else { return .failure(.invalidOldQuote) }
        let fields=PersonalFields(text:exact(text,live.note.text) ? live.note.text :
            String(text.trimmingCharacters(in:.whitespacesAndNewlines).prefix(800)),important:important)
        guard fields.important || !fields.text.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty else {
            return .failure(.deletionRequiresExplicitAction)
        }
        var selected=live.note.quote
        var selectedSpan=opened.sourceSpan
        switch choice {
        case .retainOpened: break
        case .explicitSourceSpan(let span):
            guard let candidate=literal(span,in:live.sourceText),
                  uniqueLiteral(candidate,in:live.sourceText)==span else { return .failure(.invalidSelection) }
            selected=candidate;selectedSpan=span
        }
        if exact(selected,live.note.quote) {
            guard selectedSpan==opened.sourceSpan else { return .failure(.invalidSelection) }
            if exact(fields.text,live.note.text),fields.important==live.note.important { return .success(.unchanged) }
            return .success(.personalOnly(expected:live.note,fields:fields))
        }
        // New quote is explicit and exactly selected; no inferred subject,
        // old terms, or caller-guessed capture revision transferred to it.
        let replacement=ReadingAnnotation(text:fields.text,important:fields.important,quote:selected,subject:nil)
        return .success(.explicitQuote(expected:live.note,replacement:replacement,span:selectedSpan))
    }

    private static func valid(_ c:Current)->Bool {
        guard c.generation>0,c.page>=0,c.key.utf8.count<=256,!c.key.isEmpty,
              c.sourceIdentity.count==32,c.sourceText.utf8.count<=65536,
              !c.note.quote.isEmpty,c.note.quote.utf8.count<=16384
        else { return false }
        let bundled=["reader.sample.mist","reader.sample.river","reader.sample.night","reader.sample.hills"].contains{exact($0,c.key)}
        let keyBytes=Array(c.key.utf8),prefix=Array("owned.".utf8)
        let owned=keyBytes.count==prefix.count+64 && keyBytes.starts(with:prefix) &&
            keyBytes.dropFirst(prefix.count).allSatisfy{(48...57).contains($0) || (97...102).contains($0)}
        guard bundled || owned else { return false }
        if owned {
            guard let sourceRevision=c.sourceRevision,!sourceRevision.isEmpty,sourceRevision.utf8.count<=256 else { return false }
        } else {
            guard c.sourceRevision==nil else { return false }
        }
        if let captured=c.note.capturedRevision {
            guard let currentRevision=c.sourceRevision,exact(captured,currentRevision) else { return false }
        }
        return true
    }
    private static func exact(_ a:String,_ b:String)->Bool { a.utf8.elementsEqual(b.utf8) }
    private static func optionalExact(_ a:String?,_ b:String?)->Bool {
        switch(a,b) { case(nil,nil):return true;case let(x?,y?):return exact(x,y);default:return false }
    }
    private static func arrayExact(_ a:[String]?,_ b:[String]?)->Bool {
        switch(a,b) { case(nil,nil):return true;case let(x?,y?):return x.count==y.count && zip(x,y).allSatisfy{exact($0.0,$0.1)};default:return false }
    }
    static func noteExact(_ a:ReadingAnnotation,_ b:ReadingAnnotation)->Bool {
        exact(a.text,b.text) && a.important==b.important && exact(a.quote,b.quote) &&
        optionalExact(a.subject,b.subject) && arrayExact(a.evidenceTerms,b.evidenceTerms) &&
        optionalExact(a.capturedRevision,b.capturedRevision)
    }
    private static func characterOffsets(_ source:String)->Set<Int> {
        var offsets:Set<Int>=[0]
        var n=0
        var i=source.startIndex
        while i<source.endIndex {
            let next=source.index(after:i)
            n += source[i..<next].utf8.count
            offsets.insert(n)
            i=next
        }
        return offsets
    }
    private static func literal(_ span:Span,in source:String)->String? {
        let bytes=Array(source.utf8),offsets=characterOffsets(source)
        guard span.lower>=0,span.upper>span.lower,span.upper<=bytes.count,
              span.upper-span.lower<=16384,offsets.contains(span.lower),offsets.contains(span.upper)
        else { return nil }
        return String(bytes:bytes[span.lower..<span.upper],encoding:.utf8)
    }
    private static func uniqueLiteral(_ quote:String,in source:String)->Span? {
        let bytes=Array(source.utf8),needle=Array(quote.utf8),offsets=characterOffsets(source)
        guard !needle.isEmpty,needle.count<=bytes.count,needle.count<=16384 else { return nil }
        var match:Span?
        for lower in offsets where lower<=bytes.count-needle.count {
            let upper=lower+needle.count
            guard offsets.contains(upper),bytes[lower..<upper].elementsEqual(needle) else { continue }
            guard match==nil else { return nil }
            match=Span(lower:lower,upper:upper)
        }
        return match
    }
}
