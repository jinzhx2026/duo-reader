import Foundation

/// Fill the available shelf width between catalogued books. All dimensions
/// are decided before building entities so a return always finds its ledge.
struct GalleryPacking {
    struct Binding {
        let slot: Int
        let x, width, height, depth, setback, tilt: Float
    }
    /// Approximate the horizontal view of the light field at the curved
    /// bookcloth. Only fixed volumes can be baked into the horizon. Real
    /// shadow maps and the slot luminaire handle the removable books.
    struct Contact: Hashable {
        let left, right: Int

        func exposure(u: Float, height: Float) -> Float {
            let p = SpineProfile(u)
            func blocked(_ level: Int, _ side: Float) -> Float {
                guard level != 0 else { return 0 }
                // In units of spine width. Integrate a cosine-weighted arc
                // between the visible horizon and the neighbouring shoulder.
                let reach = Float(level - 1) * 0.30 - p.z
                let dx = max(0.04, 0.55 - side * p.x)
                let sine = (dx * p.nz - reach * side * p.nx) / sqrt(dx * dx + reach * reach)
                if reach * p.nz + dx * side * p.nx <= 0 { return 0 }
                return max(0, 0.5 * (1 - sine))
            }
            let visible = 1 - blocked(left, -1) - blocked(right, 1)
            let shelf = 1 - 0.65 * exp(-height * 27)
            let top = min(1, max(0, (height - 0.77) / 0.23))
            return min(1, max(0.09, (visible + (1 - visible) * top) * shelf))
        }
    }

    /// The plank top is mapped back to front. Compute a finite contact
    /// footprint at the actual base of each tilted binding. Pixels beneath
    /// the movable volume remain clear once the book leaves the shelf.
    struct Ledge {
        static let width = 1024, height = 96
        static let depth: Float = 0.36
        let visibility: [UInt8]

        init(row: GalleryPacking) {
            let width = Self.width, height = Self.height
            let dx = ArchiveLattice.pitch / Float(width)
            let dz = Self.depth / Float(height)
            let reach: Float = 0.052
            var values = [UInt8](repeating: 255, count: width * height)
            for book in row.books where !row.removable.contains(book.slot) {
                let center = book.x + book.height * sin(book.tilt) / 2
                let half = book.width * cos(book.tilt) / 2
                let first = max(0, Int((center - half - reach) / dx) + width / 2 - 1)
                let last = min(width - 1, Int((center + half + reach) / dx) + width / 2 + 1)
                for col in first...last {
                    let x = (Float(col - width / 2) + 0.5) * dx
                    let u = max(0, abs(x - center) - half)
                    for line in 0..<height {
                        let z = (Float(line - height / 2) + 0.5) * dz
                        let v = max(0, abs(z + book.setback) - book.depth / 2)
                        let r = min(1, sqrt(u * u + v * v) / reach)
                        let sky = 0.10 + 0.90 * r * (2 - r)
                        let i = line * width + col
                        values[i] = min(values[i], UInt8((sky * 255).rounded()))
                    }
                }
            }
            visibility = values
        }
    }

    static let editionDepth: Float = 0.293
    let books: [Binding]
    private let removable: Set<Int>

    func contact(at i: Int) -> Contact {
        let b = books[i]
        func horizon(_ j: Int) -> Int {
            guard books.indices.contains(j), !removable.contains(j) else { return 0 }
            let other = books[j]
            let projection = (other.depth - b.depth) * 0.5 + b.setback - other.setback
            let ratio = projection / b.width
            return ratio < -0.12 ? 0 : ratio < 0.15 ? 1 : ratio < 0.45 ? 2 : 3
        }
        return Contact(left: horizon(i-1), right: horizon(i+1))
    }

    init(_ section: LibrarySection, slots: [Int]) {
        removable = Set(slots)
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
                                       depth: Self.editionDepth, setback: -0.052, tilt: 0))
                left = x + 0.058
                first = last + 1
            }
        }
        books = volumes
    }
}
