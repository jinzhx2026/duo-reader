import Foundation

/// A museum piece lives in the bay behind each shelf. All pieces are built
/// once in gallery coordinates, then merged into the hall’s material batches.
struct GalleryLandmark {
    typealias Point = SIMD3<Float>
    typealias Finish = ArchiveLattice.Surface
    struct Rod {
        let a, b: Point
        let width: Float
        let finish: Finish
    }

    private(set) var rods: [Rod] = []
    private let section: LibrarySection

    init(_ section: LibrarySection) {
        self.section = section
        switch section {
        case .literature: lantern()
        case .geography: river()
        case .astronomy: armillary()
        case .cartography: relief()
        }
    }

    private func world(_ p: Point) -> Point {
        // Keep the main object low in the opening. The long suspension
        // stays attached to the upper beams after scaling the exhibit.
        let scale: Float = section == .geography ? 0.43 : 0.485
        var q = p * scale + Point(0.01, 0.335, -6.85)
        if abs(p.y) >= 1.8 { q.y = p.y }
        switch section {
        case .literature: return q
        case .geography: return [-q.z, q.y, q.x]
        case .astronomy: return [-q.x, q.y, -q.z]
        case .cartography: return [q.z, q.y, -q.x]
        }
    }

    private mutating func rod(_ a: Point, _ b: Point, _ width: Float, _ finish: Finish) {
        rods.append(Rod(a: world(a), b: world(b), width: width * 0.80, finish: finish))
    }

    private mutating func path(_ points: [Point], _ width: Float, _ finish: Finish) {
        for (a, b) in zip(points, points.dropFirst()) { rod(a, b, width, finish) }
    }

    private mutating func rim(_ center: Point, _ u: Point, _ v: Point, _ width: Float, _ finish: Finish,
                              steps: Int = 48) {
        var previous = center + u
        for n in 1...steps {
            let t = Float(n) * (2 * .pi / Float(steps))
            let p = center + u * cos(t) + v * sin(t)
            rod(previous, p, width, finish)
            previous = p
        }
    }

    // A lantern with a cylindrical brass cage, annular prisms, and a warm
    // optical bull's-eye. The rear cage shows through the front lens.
    private mutating func lantern() {
        for sign: Float in [-1, 1] {
            let y = 0.49 * sign
            rim([0,y,0], [0.39,0,0], [0,0,0.39], 0.052, .bronze)
            rim([0,y + 0.027 * sign,0], [0.39,0,0], [0,0,0.39], 0.013, .amber)
            for i in 0..<4 {
                let r = 0.33 - Float(i) * 0.046
                rim([0,y + Float(i + 1) * 0.038 * sign,0], [r,0,0], [0,0,r], 0.036, .patina, steps: 28)
            }
            for x: Float in [-0.135, 0.135] {
                rod([x, y, 0], [x, 2.02 * sign, 0], 0.02, .steel)
            }
        }
        for i in 0..<8 {
            let t = Float(i) * .pi / 4 + .pi / 8
            let x = 0.37 * cos(t), z = 0.37 * sin(t)
            rod([x,-0.48,z], [x,0.48,z], 0.028, .bronze)
        }
        for i in -8...8 {
            let r = 0.305 + 0.007 * Float(8 - abs(i))
            rim([0,Float(i) * 0.054,0], [r,0,0], [0,0,r], 0.015, i.isMultiple(of: 3) ? .amber : .patina, steps: 28)
        }
        for i in 1...7 {
            let r = Float(i) * 0.039
            let z = 0.52 - 0.012 * Float(i)
            let finish: Finish = i < 3 ? .filament : (i == 7 ? .bronze : .amber)
            rim([0,0,z], [r,0,0], [0,r,0], i < 3 ? 0.046 : 0.019, finish, steps: 32)
        }
        rod([0,0,0.36], [0,0,0.52], 0.085, .filament)
    }

    // A tilted cut through a valley. Each bank follows the same channel,
    // while older strata and the watercourse are at different depths.
    private mutating func river() {
        var stream = [Point]()
        for i in 0...60 {
            let t = Float(i) / 60
            let x = 0.32 * sin(t * 11 + 0.6) + 0.09 * sin(t * 18)
            stream.append([x, 0.43 - 0.96 * t, 1.86 * t - 0.93])
        }
        path(stream, 0.093, .twilight)
        path(stream.map { $0 + Point(0,0.038,0.034) }, 0.039, .ice)
        for side: Float in [-1,1] {
            for i in 0..<12 {
                let k = Float(i)
                let points = stream.enumerated().map { j, p -> Point in
                    let t = Float(j) / 60
                    let relief = 0.052 * sin(9 * t + side + 0.19 * k)
                    let x = (1 - k * 0.045) * p.x + side * (0.107 + k * 0.071)
                    return [x, p.y + 0.018 + k * 0.022 + relief, p.z - k * 0.007]
                }
                let strata: [Finish] = [.bronze, .patina, .steel, .slate, .paper]
                path(points, 0.056, strata[i % strata.count])
                if let a = points.last {
                    rod(a, [a.x, -0.59, a.z], 0.049, .bronze)
                }
            }
            rod([side * 1.02,-0.6,0.9], [side * 1.02,1.9,0.9], 0.012, .steel)
        }
        rod([-1.02,-0.6,0.9], [1.02,-0.6,0.9], 0.035, .patina)
    }

    // The hour circle, tilted ecliptic and polar axis are separate rings.
    private mutating func armillary() {
        let north = Point(0.27,0.56,0.12)
        rod(-north * 1.33, north * 1.33, 0.022, .patina)
        rim(.zero, [0.67,0,0], [0,0.67,0], 0.033, .bronze, steps: 80)
        rim(.zero, [0.642,0,0], [0,0.642,0], 0.011, .patina, steps: 80)
        for i in 0..<72 {
            let t = Float(i) * .pi / 36
            let p = Point(cos(t),sin(t),0)
            let major = i.isMultiple(of: 6)
            rod(p * (major ? 0.56 : 0.615), p * 0.64, major ? 0.015 : 0.009, major ? .amber : .patina)
        }
        rim(.zero, [0.55,-0.26,0], [0.05,0.10,-0.59], 0.024, .patina, steps: 64)
        rim(.zero, [0.55,0.16,0], [-0.07,0.24,0.51], 0.018, .twilight, steps: 64)
        rim(.zero, north * 0.96, [-0.36,0.07,0.45], 0.023, .bronze, steps: 64)
        rim(.zero, north * 0.87, [0.41,-0.22,0.11], 0.014, .patina, steps: 64)
        for i in -4...4 {
            let r = sqrt(0.0144 - Float(i * i) * 0.00081)
            rim([0, Float(i) * 0.027,0], [r,0,0], [0,0,r], 0.03, i == 0 ? .patina : .bronze, steps: 20)
        }
        for x: Float in [-0.51, 0.51] {
            rod([x,0.446,0], [x,1.9,0], 0.013, .steel)
        }
    }

    // Tilted surveying frame, nested contour lines suspended at measured
    // intervals. Parallax separates the elevations when viewed from a side.
    private mutating func relief() {
        func chart(_ x: Float, _ z: Float, _ height: Float) -> Point {
            [x, -0.31 - z * 0.45 + height, z * 0.90 + height * 0.45]
        }
        for side: Float in [-1,1] {
            let a = chart(1.0 * side, -0.74, 0)
            let b = chart(1.0 * side, 0.74, 0)
            rod(a, b, 0.031, .patina)
            rod(a, a + Point(0,1.94,0), 0.012, .steel)
            rod(chart(-1, 0.74 * side, 0),chart(1, 0.74 * side, 0),0.026,.bronze)
        }
        for i in -3...3 {
            let d = Float(i) * 0.25
            rod(chart(d,-0.74,0), chart(d,0.74,0), 0.008, .twilight)
            rod(chart(-1,d*0.8,0), chart(1,d*0.8,0), 0.008, .twilight)
        }
        for i in 0..<16 {
            let h = Float(i) / 16
            let r = (1 - h) * 0.86
            var points = [Point]()
            for j in 0...64 {
                let t = Float(j) * .pi / 32
                let ripple = 0.91 + 0.12 * sin(t * 3 + h) + 0.08 * cos(t * 5 + 2 * h) + 0.035 * sin(t * 9)
                let x = 0.18 * h + r * ripple * cos(t)
                let z = -0.19 * h + 0.81 * r * ripple * sin(t)
                points.append(chart(x,z,h * 0.91))
            }
            let major = i.isMultiple(of: 4)
            path(points, major ? 0.021 : 0.012, major ? .ice : .twilight)
        }
    }
}
