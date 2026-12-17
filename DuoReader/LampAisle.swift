import SwiftUI

/// A side aisle of the archive, seen down the length of the book banks.
/// The four walls use a common perspective divide. Only the camera moves.
struct LampAisle: View, Animatable {
    var advance: CGFloat
    var animatableData: CGFloat {
        get { advance }
        set { advance = newValue }
    }

    @Environment(\.colorSchemeContrast) private var contrast
    private let night = Color(red: 0.012, green: 0.027, blue: 0.059)
    private let ice = Color(red: 0.45, green: 0.86, blue: 1)
    private let brass = Color(red: 1, green: 0.69, blue: 0.32)

    var body: some View {
        Canvas { context, size in
            let w = size.width, h = size.height
            let rect = CGRect(origin: .zero, size: size)
            let center = CGPoint(x: w * 0.5, y: h * 0.48)
            context.fill(Path(rect), with: .color(night))
            guard w > 0, h > 0 else { return }

            func project(_ x: CGFloat, _ y: CGFloat, _ depth: CGFloat) -> CGPoint {
                let z = depth - 0.13 * advance
                return CGPoint(x: center.x + (x - 0.026 * advance) * w * 0.5 / z,
                               y: center.y + y * h * 0.5 / z)
            }
            func stroke(_ a: CGPoint, _ b: CGPoint, _ color: Color, _ width: CGFloat) {
                var p = Path()
                p.move(to: a)
                p.addLine(to: b)
                context.stroke(p, with: .color(color), lineWidth: width)
            }
            func face(_ a: CGPoint, _ b: CGPoint, _ c: CGPoint, _ d: CGPoint, _ color: Color) {
                var p = Path()
                p.addLines([a,b,c,d])
                p.closeSubpath()
                context.fill(p, with: .color(color))
            }
            let covers: [Color] = [
                Color(red: 0.14, green: 0.27, blue: 0.36),
                Color(red: 0.15, green: 0.15, blue: 0.23),
                Color(red: 0.34, green: 0.20, blue: 0.13),
                Color(red: 0.13, green: 0.23, blue: 0.25)
            ]
            for bay in (0..<6).reversed() {
                let z = 0.8 + CGFloat(bay) * 0.46
                let light = Double(0.9 / (z + 0.2))
                for side: CGFloat in [-1, 1] {
                    func wall(_ y: CGFloat, _ d: CGFloat) -> CGPoint { project(side, y, d) }
                    for row in 0..<6 {
                        let bottom = CGFloat(row - 2) / 3
                        for i in 0..<8 {
                            let key = bay * 37 + row * 19 + i * 13 + (side > 0 ? 9 : 0)
                            let a = z + CGFloat(i) * 0.0575
                            let b = a + 0.052
                            let top = bottom - 0.22 - CGFloat(key % 7) * 0.012
                            face(wall(top,a), wall(top,b), wall(bottom,b), wall(bottom,a),
                                 covers[key % 4].opacity(light))
                            let band = top + 0.061
                            stroke(wall(band,a), wall(band,b), brass.opacity(light * 0.56), 1.1)
                            if key.isMultiple(of: 5) {
                                stroke(wall(top,a), wall(bottom,a), ice.opacity(light * 0.53), 0.8)
                            }
                        }
                        let lip = side * 0.957
                        face(wall(bottom,z), wall(bottom,z+0.46), project(lip,bottom,z+0.46),
                             project(lip,bottom,z), ice.opacity(0.14 * light))
                        stroke(project(lip,bottom,z), project(lip,bottom,z+0.46),
                               (row == 2 ? brass : ice).opacity(light * 0.68), 1.2)
                    }
                    let edge = side * 0.953
                    stroke(project(edge,-1,z), project(edge,1,z), night, 7 / z)
                    stroke(project(edge,-1,z), project(edge,1,z), brass.opacity(light * 0.67), 1.3 / z)
                    stroke(project(-1,side,z), project(1,side,z), ice.opacity(light * 0.32), 0.9)
                    for rail: CGFloat in [0.32,0.76,0.96] {
                        for sign: CGFloat in [-1,1] {
                            stroke(project(rail * sign,side,z), project(rail * sign,side,z+0.46),
                                   (rail < 0.5 ? brass : ice).opacity(light * 0.46), 1.1)
                        }
                    }
                }
            }
            // Recessed pin lights pick out the junctions along the brass rails.
            for lane: CGFloat in [-1,1] {
                for level: CGFloat in [-2,0,2] {
                    for i in 0..<7 {
                        let z = 1.04 + CGFloat(i) * 0.17
                        let c = project(0.94 * lane, level / 3, z)
                        let r = 12 / z
                        let tint = level == 0 ? brass : ice
                        let bloom = Gradient(colors: [tint.opacity(0.49), tint.opacity(0.12), .clear])
                        context.fill(Path(ellipseIn: CGRect(x: c.x-r, y: c.y-r, width: 2*r, height: 2*r)),
                                     with: .radialGradient(bloom, center: c, startRadius: 0, endRadius: r))
                        stroke(c, CGPoint(x: c.x, y: c.y + 5/z), tint, 1.6/z)
                    }
                }
            }
            // Five recessed archways share the stacks' perspective. The pair of
            // reading lights travels along the near rails as the sentence changes.
            for index in (0..<5).reversed() {
                let depth = 1.10 + CGFloat(index) * 0.31
                let proximity = max(0, 1 - abs(Double(index) - 4 * Double(advance)))
                for side: CGFloat in [-1, 1] {
                    for end: CGFloat in [-1, 1] {
                        let outer = project(0.92 * side, 0.68 * end, depth)
                        let bend = project(0.92 * side, 0.86 * end, depth)
                        let inner = project(0.72 * side, 0.96 * end, depth)
                        let rim = project(0.72 * side, 0.96 * end, depth + 0.12)
                        face(outer, bend, inner, rim, ice.opacity(0.08 + 0.12 * proximity))
                        stroke(outer, bend, ice.opacity(0.38), 1.3 / depth)
                        stroke(bend, inner, brass.opacity(0.25 + 0.72 * proximity), 2 / depth)
                        stroke(inner, rim, ice.opacity(0.56), 1.2 / depth)
                    }
                }
            }
            for side: CGFloat in [-1, 1] {
                let depth = 1.10 + 1.24 * advance
                let point = project(side * 0.92, -0.86, depth)
                let radius = 25 / depth
                let halo = Gradient(colors: [brass.opacity(0.83), brass.opacity(0.18), .clear])
                let disk = CGRect(x: point.x - radius, y: point.y - radius,
                                  width: radius * 2, height: radius * 2)
                context.fill(Path(ellipseIn: disk),
                             with: .radialGradient(halo, center: point, startRadius: 0, endRadius: radius))
                stroke(point, project(side * 0.72, -0.96, depth), brass, 2 / depth)
            }
            // A dark elliptical reading area suppresses detail behind the type.
            context.translateBy(x: center.x, y: center.y)
            context.scaleBy(x: w, y: h)
            let haze = Gradient(stops: [
                .init(color: Color(red: 0.018, green: 0.065, blue: 0.11), location: 0),
                .init(color: night.opacity(0.98), location: 0.48),
                .init(color: night.opacity(0.63), location: 0.68),
                .init(color: night.opacity(0.11), location: 0.89),
                .init(color: night.opacity(0.82), location: 1)
            ])
            context.fill(Path(CGRect(x: -1, y: -1, width: 2, height: 2)),
                         with: .radialGradient(haze, center: .zero, startRadius: 0, endRadius: 0.69))
        }
        .overlay {
            LinearGradient(stops: [.init(color: night.opacity(0.95), location: 0),
                                   .init(color: .clear, location: 0.16),
                                   .init(color: .clear, location: 0.84),
                                   .init(color: night.opacity(0.72), location: 1)],
                           startPoint: .top, endPoint: .bottom)
        }
        .overlay(night.opacity(contrast == .increased ? 0.77 : 0))
        .allowsHitTesting(false).accessibilityHidden(true)
    }
}

/// Project the same rods used in the shelf display back into its local bay.
struct LampExhibit: View, Equatable {
    static func == (lhs: Self, rhs: Self) -> Bool { lhs.section == rhs.section }
    let section: LibrarySection
    private static let exhibits = LibrarySection.allCases.map { GalleryLandmark($0).rods }
    private let gold = Color(red: 1, green: 0.76, blue: 0.4)
    private let blue = Color(red: 0.48, green: 0.87, blue: 1)

    var body: some View {
        Canvas { context, size in
            let s = min(size.width, size.height)
            let center = CGPoint(x: size.width / 2, y: size.height / 2)
            let glow = Gradient(colors: [gold.opacity(0.34), blue.opacity(0.08), .clear])
            context.fill(Path(CGRect(origin: .zero, size: size)),
                         with: .radialGradient(glow, center: center, startRadius: 0, endRadius: s * 0.54))
            // Interrupted azimuth scale. The marks stay outside the artifact.
            for i in 0..<60 {
                if abs(i % 15 - 7) <= 1 { continue }
                let theta = CGFloat(i) * .pi / 30
                let radius = s * 0.47
                let length: CGFloat = i.isMultiple(of: 5) ? 4 : 1.8
                func dial(_ r: CGFloat) -> CGPoint {
                    CGPoint(x: center.x + cos(theta) * r, y: center.y + sin(theta) * r)
                }
                var tick = Path()
                tick.move(to: dial(radius - length))
                tick.addLine(to: dial(radius))
                context.stroke(tick, with: .color(i.isMultiple(of: 5) ? gold : blue.opacity(0.55)), lineWidth: 0.8)
            }
            func local(_ p: SIMD3<Float>) -> SIMD3<Float> {
                let q: SIMD3<Float>
                switch section {
                case .literature: q = p
                case .geography: q = [p.z,p.y,-p.x]
                case .astronomy: q = [-p.x,p.y,-p.z]
                case .cartography: q = [-p.z,p.y,p.x]
                }
                return q - SIMD3<Float>(0.01,0.335,-6.85)
            }
            func point(_ p: SIMD3<Float>) -> CGPoint {
                let scale = s * 1.03 / CGFloat(1 - p.z * 0.46)
                return CGPoint(x: center.x + CGFloat(p.x + p.z * 0.28) * scale,
                               y: center.y - CGFloat(p.y - p.z * 0.25) * scale)
            }
            var warm = Path(), cool = Path(), frame = Path()
            for rod in Self.exhibits[section.rawValue] {
                let a = local(rod.a), b = local(rod.b)
                guard max(abs(a.y), abs(b.y)) < 0.64 else { continue }
                let segment = [point(a),point(b)]
                switch rod.finish {
                case .amber, .filament, .readingLight: warm.addLines(segment)
                case .ice, .guideLight, .pearl: cool.addLines(segment)
                default: frame.addLines(segment)
                }
            }
            context.stroke(frame, with: .color(blue.opacity(0.52)), lineWidth: 0.68)
            context.stroke(cool, with: .color(blue), lineWidth: 1.15)
            context.stroke(warm, with: .color(gold), lineWidth: 1.1)
        }
        .allowsHitTesting(false).accessibilityHidden(true)
    }
}


/// Two lights on the outer shelf edges. Keep this separate from the book
/// geometry so a word callback only animates the small foreground accents.
struct LampReadingLights: View, Animatable {
    var progress: CGFloat
    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }
    @Environment(\.colorSchemeContrast) private var contrast

    var body: some View {
        Canvas { context, size in
            let y = size.height * (0.20 + 0.58 * progress)
            let inset = min(16, size.width * 0.035)
            let amber = Color(red: 1, green: 0.75, blue: 0.37)
            let ice = Color(red: 0.54, green: 0.87, blue: 1)
            for x in [inset, size.width - inset] {
                let point = CGPoint(x: x, y: y)
                let halo = Gradient(colors: [amber.opacity(0.65), amber.opacity(0.18), .clear])
                let bloom = CGRect(x: x - 18, y: y - 18, width: 36, height: 36)
                context.fill(Path(ellipseIn: bloom),
                             with: .radialGradient(halo, center: point, startRadius: 0, endRadius: 18))
                var rail = Path()
                rail.move(to: CGPoint(x: x, y: y - 32))
                rail.addLine(to: CGPoint(x: x, y: y + 12))
                context.stroke(rail, with: .linearGradient(
                    Gradient(colors: [.clear, ice.opacity(0.7), amber, .clear]),
                    startPoint: CGPoint(x: x, y: y - 32), endPoint: CGPoint(x: x, y: y + 12)),
                    lineWidth: 1.5)
                context.fill(Path(ellipseIn: CGRect(x: x - 3, y: y - 3, width: 6, height: 6)),
                             with: .color(.white))
            }
        }
        .opacity(contrast == .increased ? 0.45 : 1)
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}
