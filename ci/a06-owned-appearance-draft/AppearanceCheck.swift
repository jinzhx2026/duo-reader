import Foundation

@main enum AppearanceCheck {
    static func main() {
        let normal = OwnedReadingAppearance(points:20,dim:0)
        precondition(normal.scaled(20)==20 && normal.scaled(28)==28 && normal.brightnessPercent==100)
        let large = OwnedReadingAppearance(points:24,dim:0.25)
        precondition(large.scaled(20)==24 && abs(large.scaled(28)-33.6)<0.001)
        precondition(large.brightnessPercent==75)
        // Dynamic Type remains proportional; not a fixed font overwrite.
        precondition(large.scaled(40)==48)
        let small = OwnedReadingAppearance(points:12,dim:2)
        precondition(small.points==16 && small.scaled(20)==16 && small.brightnessPercent==64)
        precondition(OwnedReadingAppearance(points:Int.max,dim:.nan).brightnessPercent==100)
        precondition(OwnedReadingAppearance(points:Int.max,dim:-1).points==24)
        precondition(ReaderAppearanceScope.full.allowsLayout)
        precondition(!ReaderAppearanceScope.ownedText.allowsLayout)
        print("owned text appearance checks passed")
    }
}
