import Foundation

/// Runs against actual extracted VisibleReading from the prepared PersonalShelf.
@main
struct AnnotationAdmissionTests {
    static func main() {
        let viewport = CGRect(x: 0, y: 0, width: 320, height: 100)
        let rows = [2: CGRect(x: 4, y: -800, width: 312, height: 850),
                    3: CGRect(x: 4, y: 66, width: 312, height: 1000),
                    4: CGRect(x: 4, y: 1082, width: 312, height: 80)]
        func target(_ index: Int, _ frames: [Int: CGRect]? = nil,
                    _ bounds: CGRect? = nil, em: CGFloat = 24,
                    active: Bool = true, idle: Bool = true,
                    blocked: Bool = false, current: Bool = true) -> Int? {
            VisibleReading.annotationTarget(index, rows: frames ?? rows, viewport: bounds ?? viewport, em: em,
                                            active: active, idle: idle, blocked: blocked, current: current)
        }
        // Earlier visible paragraph remains reading history anchor, but the
        // actual tapped long next row (center off viewport) owns its annotation.
        precondition(VisibleReading.anchor(rows, viewport, nil, em: 24) == 2)
        precondition(target(3) == 3)
        precondition(target(2) == 2)
        precondition(target(4) == nil)
        precondition(target(99) == nil)
        let longContinuation = [3: CGRect(x: 4, y: -900, width: 312, height: 1000),
                                4: CGRect(x: 4, y: 116, width: 312, height: 80)]
        precondition(target(3, longContinuation) == 3)
        precondition(target(4, longContinuation) == nil) // absolutely no fallback
        let clipped = [2: rows[2]!, 3: CGRect(x: 4, y: 95, width: 312, height: 1000)]
        precondition(target(3, clipped) == nil)
        precondition(target(3, rows, CGRect.zero) == nil)
        precondition(target(3, idle: false) == nil)
        precondition(target(3, active: false) == nil)
        precondition(target(3, blocked: true) == nil)
        precondition(target(3, current: false) == nil)
        // Existing visibility behavior for an intrinsically short visible row.
        let short = [3: CGRect(x: 4, y: 20, width: 312, height: 12)]
        precondition(target(3, short) == 3)
        print("E01 exact tapped imported row admission OK")
    }
}
