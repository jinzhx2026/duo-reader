import Foundation

@main struct LibraryRestoreEligibilityFixture {
    static func main() {
        let vertical=CGRect(x:450,y:0,width:51,height:669)
        let horizontal=CGRect(x:0,y:450,width:669,height:51)
        let outer=ReaderLayout(size:CGSize(width:466,height:678),division:vertical,active:true,posture:.closed)
        let inner=ReaderLayout(size:CGSize(width:951,height:669),division:vertical,active:true,posture:.open)
        let stacked=ReaderLayout(size:CGSize(width:669,height:951),division:horizontal,active:true,posture:.partial)
        let flatStacked=ReaderLayout(size:CGSize(width:669,height:951),division:horizontal,active:false,posture:.open)
        let compact=ReaderLayout(size:CGSize(width:466,height:669),division:vertical,active:true,posture:.open,compactPane:true)
        let phone=ReaderLayout(size:CGSize(width:390,height:844))
        let phoneLandscape=ReaderLayout(size:CGSize(width:844,height:390))
        precondition(!outer.spread && !outer.stacked && inner.spread && !inner.stacked)
        precondition(stacked.spread && stacked.stacked && flatStacked.spread && flatStacked.stacked &&
                     !compact.spread && !compact.stacked && !phone.spread && !phoneLandscape.spread)
        let layouts=[outer,inner,stacked,flatStacked,compact,phone,phoneLandscape]
        let edges:[FixtureBarEdge?]=[nil,.leading,.trailing]
        var oldMissing=0,cases=0
        for layout in layouts {
            for edge in edges {
                let viewport=FixtureViewport(layout:layout,barEdge:edge)
                let native=FixtureLibraryRestore.native(viewport,controlsReady:true,reading:false)
                let old=FixtureLibraryRestore.oldEmbedded(viewport)
                let embedded=FixtureLibraryRestore.embedded(viewport)
                // Both are conditions inside the existing browsingOnly branch,
                // not measured visibility or AX hit testing.
                precondition(native != embedded)
                precondition(native==viewport.systemTools)
                if layout.stacked && edge != nil {
                    precondition(!native && !old && embedded)
                    oldMissing+=1
                } else {
                    precondition(old==embedded)
                }
                precondition(!FixtureLibraryRestore.native(viewport,controlsReady:false,reading:false))
                precondition(!FixtureLibraryRestore.native(viewport,controlsReady:true,reading:true))
                cases+=1
            }
        }
        precondition(cases==21 && oldMissing==4)
        print("A_DUO_LIBRARY_RESTORE_ELIGIBILITY_ONLY_OK")
    }
}
