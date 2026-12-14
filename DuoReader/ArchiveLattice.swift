import Foundation

/// An open archive of interlocking bays. Narrow ribs are separated by air,
/// so occlusion and reflections change when looking into a different bay.
struct ArchiveLattice {
    enum Surface: Int, CaseIterable {
        case coal, steel, bronze, paper, slate, pearl, filament, ice, amber
    }
    struct Solid {
        let center: SIMD3<Float>
        let size: SIMD3<Float>
        let surface: Surface
        let isBook: Bool
    }
    private(set) var solids: [Solid] = []
    private var random: UInt32 = 87119

    init() {
        // The first bookcase is at world Z -0.55. This entire structure
        // starts behind its swept volume and opens into the distance.
        for level in 0..<9 {
            let z = -3.55 * Float(level)
            let radius = min(3, 1 + level / 2)
            for i in (-radius)..<radius {
                let offset = 3.52 * (Float(i) + 0.5)
                bundle(axis: 0, crossing: offset, depth: z, length: 24)
                bundle(axis: 1, crossing: offset, depth: z, length: 24)
                bank(axis: 0, crossing: offset, depth: z, level: level)
                if level.isMultiple(of: 2) {
                    bank(axis: 1, crossing: offset, depth: z, level: level)
                }
            }
        }
        for x in -3..<3 {
            for y in -3..<3 {
                let u = (Float(x) + 0.5) * 3.52
                let v = (Float(y) + 0.5) * 3.52
                // Page edges leave the intersections in the third direction.
                for i in 0..<26 {
                    let dx = (Float(i % 6) - 2.5) * 0.066
                    let dy = (Float(i / 6) - 1.5) * 0.086
                    let width = 0.009 + unit() * 0.045
                    let extent = 29 + unit() * 2.1
                    let finish: Surface = i == 15 ? .filament : finishForRib(i)
                    add([u + dx, v + dy, -28 + extent / 2], [width, 0.038, extent], finish)
                }
            }
        }
    }

    private mutating func unit() -> Float {
        random = 1664525 &* random &+ 1013904223
        return Float(random >> 8) / 16777216
    }

    private func finishForRib(_ i: Int) -> Surface {
        let palette: [Surface] = [.coal, .bronze, .steel, .coal, .slate, .paper,
                                  .coal, .steel, .pearl, .slate, .coal, .bronze]
        return palette[i % palette.count]
    }

    private mutating func add(_ center: SIMD3<Float>, _ size: SIMD3<Float>, _ surface: Surface,
                              book: Bool = false) {
        solids.append(Solid(center: center, size: size, surface: surface, isBook: book))
    }

    private mutating func bundle(axis: Int, crossing: Float, depth: Float, length: Float) {
        let other = 1 - axis
        for i in 0..<22 {
            var p = SIMD3<Float>(repeating: 0)
            var extent = SIMD3<Float>(repeating: 0)
            let strip = Float(i) - 10.5
            p[other] = crossing + strip * 0.022
            p.z = depth - unit() * 0.28 - Float(axis) * 0.11
            extent[axis] = length
            extent[other] = 0.006 + unit() * 0.014
            extent.z = 0.035 + unit() * 0.11
            let material: Surface
            switch i {
            case 3: material = axis == 0 ? .filament : .amber
            case 8: material = axis == 0 ? .ice : .filament
            case 18: material = .pearl
            default: material = finishForRib(i + Int(unit() * 6))
            }
            add(p, extent, material)
        }
    }

    private mutating func bank(axis: Int, crossing: Float, depth: Float, level: Int) {
        // A shelf in the next cell can be perpendicular to this one.
        // Leave a central void and alternate which faces contain books.
        let sign: Float = crossing > 0 ? 1 : -1
        let direction: Float = level.isMultiple(of: 2) ? sign : -sign
        let along = level % 3 == 0 ? Float.zero : direction * 3.52
        for i in 0..<37 {
            let height = 0.22 + 0.19 * unit()
            var p = SIMD3<Float>(repeating: 0)
            p[axis] = along + (Float(i) - 18) * 0.080
            p[1 - axis] = crossing + direction * (0.24 + height / 2)
            p.z = depth - 0.07 + unit() * 0.12
            var size = SIMD3<Float>(repeating: 0.235)
            size[axis] = 0.059 + 0.018 * unit()
            size[1 - axis] = height
            let style = finishForRib(Int(unit() * 12))
            add(p, size, style, book: true)
            if i.isMultiple(of: 4) {
                p[1 - axis] += height * 0.23 * direction
                p.z += size.z / 2
                size[1 - axis] = 0.012
                size.z = 0.004
                add(p, size, .bronze)
            }
        }
    }
}
