import Foundation

/// The observer starts in a void at the centre of a three-dimensional grid.
/// Each bundle is a continuous extrusion along one of the three spatial axes.
/// A neighbouring bay can have a different local "up" from this one.
struct ArchiveLattice {
    static let pitch: Float = 4.4
    static let ledge: Float = -0.86

    enum Surface: Int, CaseIterable {
        case coal, steel, bronze, paper, slate, pearl, filament, ice, amber
        case distant, recess, patina, twilight, readingLight, guideLight
    }

    struct Solid {
        let center: SIMD3<Float>
        let size: SIMD3<Float>
        let surface: Surface
        let isBook: Bool
    }

    private(set) var solids: [Solid] = []
    private var random: UInt32 = 87119

    private let includePlaceholderBooks: Bool

    init(tiers: Int = 8, includePlaceholderBooks: Bool = true) {
        self.includePlaceholderBooks = includePlaceholderBooks
        for axis in 0..<3 {
            for u in -3..<3 {
                for v in -3..<3 {
                    let a = (Float(u) + 0.5) * Self.pitch
                    let b = (Float(v) + 0.5) * Self.pitch
                    let near = max(abs(a), abs(b)) < Self.pitch
                    let origin = coordinates(axis, 0, a, b)
                    bundle(axis, origin, near: near)
                    for lane in -2...2 {
                        // Break up the vanishing lines with books on different faces.
                        if !near && (axis + u + v + lane).isMultiple(of: 3) { continue }
                        let flip = (u + v + lane + axis).isMultiple(of: 2)
                        let sign: Float = (flip ? b : a) > 0 ? -1 : 1
                        let anchor = origin + coordinates(axis, Float(lane) * Self.pitch, 0, 0)
                        bank(axis, anchor, side: flip, direction: sign, detailed: near)
                    }
                }
            }
        }
        for axis in 0..<3 { continuation(axis) }
        for axis in [0,2] {
            for direction: Float in [-1,1] {
                stacks(axis: axis, direction: direction, tiers: min(8, max(1, tiers)))
            }
        }
        // Crosspieces suspend the four searchable galleries between the main
        // shafts. They are in the same coordinate system as the printed spines.
        for axis in [0, 2] {
            for sign: Float in [-1, 1] {
                for i in 0..<14 {
                    let y = Self.ledge - 0.044 - Float(i) * 0.013
                    let offset = sign * (Self.pitch + unit() * 0.24)
                    let p: SIMD3<Float> = axis == 0 ? [0, y, offset] : [offset, y, 0]
                    let s: SIMD3<Float> = axis == 0 ? [Self.pitch, 0.009, 0.19] : [0.19, 0.009, Self.pitch]
                    add(p, s, i == 5 ? .amber : rib(i))
                }
                for side: Float in [-1, 1] {
                    let edge = side * Self.pitch / 2
                    for i in 0..<7 {
                        let x = edge + 0.025 * Float(i - 3)
                        let y = Self.ledge - 0.056 - Float(i) * 0.014
                        let z = sign * Self.pitch
                        let p: SIMD3<Float> = axis == 0 ? [x, y, z] : [z, y, x]
                        let s: SIMD3<Float> = axis == 0 ? [0.018, 0.042, Self.pitch] : [Self.pitch, 0.042, 0.018]
                        add(p, s, i == 3 ? .filament : rib(i))
                    }
                }
            }
        }
    }

    /// A second pair of full-height book bays sits beyond each exhibit.
    /// Leave the centre and overhead routes open to the deeper lattice.
    private mutating func stacks(axis: Int, direction: Float, tiers: Int) {
        func whereAt(_ x: Float, _ y: Float, _ z: Float) -> SIMD3<Float> {
            axis == 0 ? [direction * z, y, x] : [x, y, direction * z]
        }
        func extent(_ w: Float, _ h: Float, _ d: Float) -> SIMD3<Float> {
            axis == 0 ? [d,h,w] : [w,h,d]
        }
        for side: Float in [-1,1] {
            let z = Self.pitch * 2 + 0.37 * side * direction
            let x = side * 1.28
            add(whereAt(x,0,z+0.19), extent(1.25,3.6,0.05), .coal)
            for post: Float in [-0.638,0.638] {
                add(whereAt(x + post,0,z), extent(0.072,3.66,0.40), .steel)
                add(whereAt(x + post,0,z-0.205), extent(0.025,3.66,0.034), .patina)
            }
            let first = (8 - tiers) / 2
            for level in first...(first + tiers) {
                let base = -1.78 + Float(level) * 0.445
                add(whereAt(x,base,z), extent(1.25,0.042,0.376), .bronze)
                add(whereAt(x,base,z-0.191), extent(1.25,0.009,0.012), .patina)
                if level == first + tiers { break }
                let count = 14 + Int(unit() * 5)
                if !includePlaceholderBooks {
                    for _ in 0..<count { skipBookDraws() }
                    continue
                }
                let step = 1.196 / Float(count)
                for j in 0..<count {
                    let h = 0.248 + unit() * 0.144
                    let width = step * (0.91 + 0.07 * unit())
                    let u = x - 0.598 + (Float(j) + 0.5) * step
                    let v = base + 0.021 + h / 2
                    let depth = z - 0.04 * unit()
                    add(whereAt(u,v,depth), extent(width,h,0.29), rib(Int(12 * unit())), book: true)
                }
            }
        }
    }

    // Every principal sight line used to run out after the third bay.
    // Beyond the individual bindings, combine whole rows into shaded lintels,
    // with successively dimmer parallel light rails. The six directions meet
    // at the same intersections. There are no image planes between the bays.
    private mutating func continuation(_ axis: Int) {
        // Beyond the last crosspiece the light well ends in a recessed
        // louvred baffle rather than exposing the black camera clear colour.
        for sign: Float in [-1, 1] {
            let terminus = Self.pitch * 13 * sign
            add(coordinates(axis, terminus, 0, 0), coordinates(axis, 0.24, 5.4, 5.4), .recess)
            for i in -8...8 {
                let f: Surface = i == 0 ? .twilight : .distant
                add(coordinates(axis, terminus - 0.24 * sign, Float(i) * 0.29, 0),
                    coordinates(axis, 0.16, 0.20, 4.8), f)
            }
        }
        for level in 3...12 {
            let depth = (Float(level) + 0.5) * Self.pitch
            for sign: Float in [-1, 1] {
                for i in -level..<level {
                    let crossing = (Float(i) + 0.5) * Self.pitch
                    for along in [true, false] {
                        let center = sign * depth
                        let length = 2 * depth
                        func place(_ shift: Float, _ height: Float, _ z: Float, _ width: Float,
                                   _ finish: Surface) {
                            let c = crossing + shift
                            let p = coordinates(axis, along ? 0 : c, along ? c : 0, center - sign * z)
                            let s = coordinates(axis, along ? length : height, along ? height : length, width)
                            add(p, s, finish)
                        }
                        let broad: Surface = level < 6 ? .distant : .recess
                        place(0, 0.82, 0, 0.55, broad)
                        let edge: Float = (level + i).isMultiple(of: 2) ? 1 : -1
                        let glint: Surface = level < 7 ? (along ? .patina : .twilight) : .distant
                        place(0.24 * edge, 0.058, 0.30, 0.07, glint)
                        if level <= 7 {
                            place(-0.44 * edge, 0.13, 0.07, 0.52, .recess)
                            place(-0.32 * edge, 0.024, 0.31, 0.04, .twilight)
                        }
                    }
                }
            }
        }
    }

    private func coordinates(_ axis: Int, _ x: Float, _ y: Float, _ z: Float) -> SIMD3<Float> {
        switch axis {
        case 0: return [x, y, z]
        case 1: return [z, x, y]
        default: return [y, z, x]
        }
    }

    private mutating func unit() -> Float {
        random = 1664525 &* random &+ 1013904223
        return Float(random >> 8) / 16777216
    }

    private func rib(_ i: Int) -> Surface {
        let palette: [Surface] = [.coal, .bronze, .steel, .coal, .slate, .paper,
                                  .coal, .steel, .pearl, .slate, .coal, .bronze]
        return palette[i % palette.count]
    }

    private mutating func add(_ center: SIMD3<Float>, _ size: SIMD3<Float>, _ surface: Surface,
                              book: Bool = false) {
        solids.append(Solid(center: center, size: size, surface: surface, isBook: book))
    }

    private mutating func bundle(_ axis: Int, _ origin: SIMD3<Float>, near: Bool) {
        // A graphite core occludes the return side. Staggered metal and paper
        // laminations catch glancing light along all four sides, even from above.
        let length = Self.pitch * 7
        add(origin, coordinates(axis, length, 0.52, 0.52), .coal)
        for face in 0..<4 {
            let swap = face.isMultiple(of: 2)
            let sign: Float = face < 2 ? -1 : 1
            let count = near ? 22 : 10
            let step = Float(0.73) / Float(count)
            for i in 0..<count {
                let along = step * (Float(i) + 0.5) - 0.365
                let illuminated = near && (i == 6 || i == 17)
                let depth = illuminated ? Float(0.148) : 0.042 + unit() * 0.090
                let outer = sign * (0.254 + depth / 2)
                let width = step * (illuminated ? 0.46 : (0.36 + unit() * 0.62))
                let p = coordinates(axis, 0, swap ? along : outer, swap ? outer : along)
                let s = coordinates(axis, length, swap ? width : depth, swap ? depth : width)
                var finish = rib(i + Int(unit() * 11))
                if near && i == 6 { finish = face == 0 ? .filament : .steel }
                if near && i == 17 { finish = face == 1 ? (axis == 1 ? .ice : .twilight) : .bronze }
                add(origin + p, s, finish)
            }
            // Pair short task lights with a dark recess at the intersections.
            // Each fixture is fixed to a column and is occluded by real books.
            guard near else { continue }
            for lane in -1...1 {
                let parity = (axis + face + lane).isMultiple(of: 2)
                let x = Float(lane) * Self.pitch + (parity ? 1.16 : -1.16)
                let u: Float = parity ? 0.165 : -0.165
                let z = sign * 0.411
                let housing = coordinates(axis, x, swap ? u : z, swap ? z : u)
                let size = coordinates(axis, 0.88, swap ? 0.17 : 0.052, swap ? 0.052 : 0.17)
                add(origin + housing, size, .coal)
                let v = sign * 0.441
                let diffuser = coordinates(axis, x, swap ? u : v, swap ? v : u)
                let aperture = coordinates(axis, 0.79, swap ? 0.15 : 0.012, swap ? 0.012 : 0.15)
                add(origin + diffuser, aperture, parity ? .readingLight : .guideLight)
            }
        }
    }

    // Preserve the sequence for every later rail, fixture and decorative band.
    private mutating func skipBookDraws() {
        for _ in 0..<4 { _ = unit() }
    }

    private mutating func bank(_ axis: Int, _ origin: SIMD3<Float>, side: Bool,
                               direction: Float, detailed: Bool) {
        let count = detailed ? 43 : 25
        let step = (Self.pitch - 0.84) / Float(count)
        for i in 0..<count {
            let hasBand = detailed && !i.isMultiple(of: 3)
            if !includePlaceholderBooks && !hasBand {
                skipBookDraws()
                continue
            }
            let height = 0.27 + 0.24 * unit()
            let x = (Float(i) - Float(count - 1) / 2) * step
            let y = direction * (0.372 + height / 2)
            let z = (unit() - 0.5) * 0.13
            let width = step * (0.76 + 0.21 * unit())
            let p = origin + coordinates(axis, x, side ? z : y, side ? y : z)
            let style = rib(Int(unit() * 12))
            if includePlaceholderBooks {
                let s = coordinates(axis, width, side ? 0.29 : height, side ? height : 0.29)
                add(p, s, style, book: true)
            }
            if hasBand {
                let line = direction * height * 0.26
                let band = coordinates(axis, 0, side ? 0 : line, side ? line : 0)
                let edge = coordinates(axis, width * 0.93, side ? 0.295 : 0.012, side ? 0.012 : 0.295)
                add(p + band, edge, style == .coal ? .paper : .bronze)
            }
        }
    }
}
