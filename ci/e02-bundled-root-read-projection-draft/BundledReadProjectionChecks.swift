import Foundation

@main struct BundledReadProjectionChecks {
    // Synthetic identity markers, not an implementation of root authorization.
    private final class FixtureReadMarker:BundledReadPresentationCapability {}
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_BUNDLED_READ_PROJECTION_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded bundled read value fixture")
    }
    static func main() {
        typealias K=BundledReadKey
        typealias S=BundledRootReadState
        typealias P=BundledLastAcknowledged
        guard K.allCases.count==4,K(exact:"reader.sample.mist")==K.mist,K(exact:"reader.sample.river")==K.river,
              K(exact:"reader.sample.night")==K.night,K(exact:"reader.sample.hills")==K.hills,
              K(exact:"owned.reader.sample.mist")==nil,K(exact:"reader.sample.Mist")==nil,K(exact:"reader.sample.mist ")==nil,
              K(exact:"reader.sample.unknown")==nil,K.mist.pageCount>2,K.river.pageCount>2
        else { fail("keys") }
        let mistHash=Data(repeating:1,count:32),riverHash=Data(repeating:2,count:32)
        var record=ReadingRecord(page:1);record.toggleBookmark()
        record.visit(ReadingWindow(count:K.mist.pageCount,spread:true,anchor:1))
        record.annotate(1,ReadingAnnotation(text:"read projection fixture",important:true,quote:LibraryText.harbor.pages[1],subject:nil))
        var imported=record;imported.paragraphCount=3
        guard P(key:.mist,sourceIdentity:Data(),origin:.migratedLegacy,revision:2,record:record)==nil,
              P(key:.mist,sourceIdentity:mistHash,origin:.migratedLegacy,revision:0,record:record)==nil,
              P(key:.mist,sourceIdentity:mistHash,origin:.migratedLegacy,revision:2,record:ReadingRecord(page:K.mist.pageCount))==nil,
              P(key:.mist,sourceIdentity:mistHash,origin:.migratedLegacy,revision:2,record:imported)==nil,
              let mist=P(key:.mist,sourceIdentity:mistHash,origin:.migratedLegacy,revision:2,record:record),
              let river=P(key:.river,sourceIdentity:riverHash,origin:.explicitlyCreated,revision:1,record:ReadingRecord(page:0))
        else { fail("snapshot") }
        let m=FixtureReadMarker(),r=FixtureReadMarker()
        let admitted=S.admitted(mist,readPresentation:m),new=S.admitted(river,readPresentation:r)
        let read=admitted.shelf(expected:.mist,protectedDisplayAllowed:true)
        let genuineNew=new.shelf(expected:.river,protectedDisplayAllowed:true)
        guard read.availability == .admitted,read.lastAcknowledged==mist,read.originalPage==1,
              read.visitedCount==record.seen.count,read.noteCount==1,read.importantCount==1,
              read.bookmark==record.shelfBookmark(count:K.mist.pageCount),
              genuineNew.availability == .admitted,genuineNew.originalPage==0,genuineNew.noteCount==0,
              genuineNew.visitedCount==0,genuineNew.bookmark==ReadingRecord.ShelfBookmark.unopened
        else { fail("current") }
        var local=read.lastAcknowledged!.record;local.page=0
        guard local != mist.record,admitted.shelf(expected:.mist,protectedDisplayAllowed:true)==read else { fail("copy") }
        let needs=S.needsExplicitCreation(.mist),held=S.held(.mist,lastAcknowledged:mist),emptyHeld=S.held(.mist,lastAcknowledged:nil),
            missing=S.unavailable(.mist),mismatched=S.held(.mist,lastAcknowledged:river),withoutToken=S.admitted(mist,readPresentation:nil)
        let needsRead=needs.shelf(expected:.mist,protectedDisplayAllowed:true),heldRead=held.shelf(expected:.mist,protectedDisplayAllowed:true)
        guard needsRead.availability == .needsExplicitCreation,needsRead.lastAcknowledged==nil,needsRead.originalPage==nil,
              needsRead.bookmark==nil,needsRead.visitedCount==nil,needsRead.noteCount==nil,needsRead.importantCount==nil,
              heldRead.availability == .held,heldRead.lastAcknowledged==mist,heldRead.bookmark==read.bookmark,
              emptyHeld.shelf(expected:.mist,protectedDisplayAllowed:true).availability == .held,
              emptyHeld.shelf(expected:.mist,protectedDisplayAllowed:true).bookmark==nil,
              mismatched.shelf(expected:.mist,protectedDisplayAllowed:true).availability == .unavailable,
              withoutToken.shelf(expected:.mist,protectedDisplayAllowed:true)==read
        else { fail("states") }
        for value in [admitted,new,needs,held,emptyHeld,missing,mismatched,withoutToken] {
            let masked=value.shelf(expected:.mist,protectedDisplayAllowed:false)
            guard masked.availability == .unavailable,masked.lastAcknowledged==nil,masked.bookmark==nil,
                  masked.originalPage==nil,masked.visitedCount==nil,masked.noteCount==nil,masked.importantCount==nil,
                  value.atlasCandidate(expected:.mist,protectedDisplayAllowed:false)==nil else { fail("protected") }
        }
        for value in [needs,held,emptyHeld,missing,mismatched,withoutToken,new] {
            guard value.atlasCandidate(expected:.mist,protectedDisplayAllowed:true)==nil else { fail("atlas") }
        }
        guard admitted.shelf(expected:.river,protectedDisplayAllowed:true).lastAcknowledged==nil,
              admitted.shelf(expected:.river,protectedDisplayAllowed:true).availability == .unavailable,
              let candidate=admitted.atlasCandidate(expected:.mist,protectedDisplayAllowed:true),
              candidate.display==mist,candidate.capability === m,
              let pair=S.atlasPair(first:admitted,firstKey:.mist,second:new,secondKey:.river,protectedDisplayAllowed:true),
              pair.0.display==mist,pair.1.display==river,pair.0.capability === m,pair.1.capability === r,
              S.atlasPair(first:admitted,firstKey:.mist,second:held,secondKey:.river,protectedDisplayAllowed:true)==nil,
              S.atlasPair(first:admitted,firstKey:.mist,second:new,secondKey:.mist,protectedDisplayAllowed:true)==nil,
              S.atlasPair(first:admitted,firstKey:.mist,second:S.admitted(river,readPresentation:m),secondKey:.river,protectedDisplayAllowed:true)==nil,
              S.atlasPair(first:admitted,firstKey:.mist,second:new,secondKey:.river,protectedDisplayAllowed:false)==nil
        else { fail("pair") }
        print("E02_BUNDLED_ROOT_READ_PROJECTION_VALUE_BOUNDARY_OK")
    }
}
