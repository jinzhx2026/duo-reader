import Foundation

/// Fill the available shelf width between catalogued books. All dimensions
/// are decided before building entities so a return always finds its ledge.
struct GalleryPacking {
    struct Binding {
        let slot: Int
        let x, width, height, depth, setback, tilt: Float
    }
    let books: [Binding]

    init(_ section: LibrarySection, slots: [Int]) {
        var state = UInt32(90217 + section.rawValue * 919)
        func next() -> Float {
            state = state &* 1664525 &+ 1013904223
            return Float(state >> 8) / 16777216
        }
        var volumes: [Binding] = []
        var left: Float = -2.145
        var first = 0
        for last in slots.sorted() + [51] {
            let x = Float(last - 25) * 0.083
            let right: Float = last == 51 ? 2.145 : x - 0.058
            let widths = (first..<last).map { _ in 0.43 + 0.95 * next() }
            let scale = (right - left) / max(0.01, widths.reduce(0,+))
            for i in first..<last {
                let span = widths[i - first] * scale
                let h = 0.28 + next() * 0.147
                let shift: Float = span > 0.092 && next() < 0.24 ? (next() - 0.5) * 0.052 : 0
                let w = span - abs(shift) - 0.003
                let d = h * 0.51 + 0.048 + 0.04 * next()
                volumes.append(Binding(slot: i, x: left + span / 2, width: w, height: h, depth: d,
                                       setback: (next() - 0.5) * 0.053, tilt: atan(shift / h)))
                left += span
            }
            if last != 51 {
                volumes.append(Binding(slot: last, x: x, width: 0.104, height: 0.44,
                                       depth: 0.293, setback: -0.052, tilt: 0))
                left = x + 0.058
                first = last + 1
            }
        }
        books = volumes
    }
}
