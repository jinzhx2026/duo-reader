import Foundation

@main struct GeometryChecks {
    static func main() {
        let viewport = CGRect(x: 0, y: 0, width: 402, height: 874)
        // Genuine failed AX frame metadata, used only as a geometry unit vector.
        let first = CGRect(x: 16, y: 96.333, width: 160, height: 33.667)
        let target = CGRect(x: 16, y: 506, width: 365, height: 472)
        let both = [0: first, 10: target]
        precondition(VisibleReading.anchor(both, viewport, 10) == 10)
        precondition(!VisibleReading.restorationReached(both, viewport, 10))
        precondition(VisibleReading.restorationReached([0: CGRect(x:16,y:-40,width:160,height:33),10:target],viewport,10))
        precondition(!VisibleReading.restorationReached([10:target], .zero, 10))
        precondition(!VisibleReading.restorationReached([0:first], viewport, 10))
        // A preceding clipped sliver below one em cannot block actual target.
        precondition(VisibleReading.restorationReached([9:CGRect(x:16,y:-40,width:365,height:45),10:target],viewport,10))
        // Final page that cannot top-align is not labeled success; caller's
        // existing finite retry budget ends without altering preferred record.
        let end = [27:CGRect(x:16,y:20,width:365,height:300),28:CGRect(x:16,y:340,width:365,height:100)]
        precondition(VisibleReading.anchor(end,viewport,28) == 28)
        precondition(!VisibleReading.restorationReached(end,viewport,28))
        precondition(VisibleReading.restorationReached([0:first],viewport,0))
        print("DOCX_RESTORE_GEOMETRY_CHECKS_OK")
    }
}
