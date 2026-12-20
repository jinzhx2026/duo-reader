import SwiftUI

/// The two facing sheets use the same low-contrast fibre pattern in the
/// stationary pages and in the Metal print. Shadows stay in display space.
struct BookPaper: View {
    let tone: PaperTone
    private static let stock: UIImage? = {
        let width = 256
        var seed: UInt32 = 3071
        var pixels = [UInt8](repeating: 0, count: width * width)
        for i in pixels.indices {
            seed = seed &* 1664525 &+ 1013904223
            let value = Int(seed >> 24)
            let neighbor = i % width == 0 ? 128 : Int(pixels[i-1])
            pixels[i] = UInt8((3 * value + neighbor) / 4)
        }
        guard let data = CGDataProvider(data: Data(pixels) as CFData),
              let image = CGImage(width: width, height: width, bitsPerComponent: 8,
                                   bitsPerPixel: 8, bytesPerRow: width,
                                   space: CGColorSpaceCreateDeviceGray(),
                                   bitmapInfo: CGBitmapInfo(rawValue: 0), provider: data,
                                   decode: nil, shouldInterpolate: false, intent: .defaultIntent)
        else { return nil }
        return UIImage(cgImage: image, scale: 2, orientation: .up)
    }()

    var body: some View {
        tone.color.overlay {
            if let texture = Self.stock {
                Image(uiImage: texture).resizable(resizingMode: .tile)
                    .interpolation(.none).opacity(0.033)
            }
        }
    }
}

/// The narrow dark contact at the binding is flanked by curved shoulders
/// catching oblique light. No perspective transform shrinks the paper.
struct OpenBinding: View {
    let layout: ReaderLayout
    @Environment(\.accessibilityReduceMotion) private var reducedMotion
    let hinge: ReaderHinge
    let depth: CGFloat
    var fold: CGFloat = 1

    var body: some View {
        let relief = hinge.relief(reduced: reducedMotion)
        let bend = reducedMotion ? 0 : hinge.shadow(active: layout.fold != nil)
        let stock = min(11, layout.extent * 0.021)
        let length = layout.extent
        let breadth = min(length * 0.16, 100 + 46 * CGFloat(bend))
        let shade = Color(red: 0.18, green: 0.105, blue: 0.047)
        let binding = Gradient(stops: [
            .init(color: .clear, location: 0),
            .init(color: .white.opacity(0.24), location: 0.21),
            .init(color: shade.opacity(0.025 + bend * 0.055), location: 0.34),
            .init(color: shade.opacity(0.135 + bend * 0.10), location: 0.449),
            .init(color: shade.opacity(0.32 + bend * 0.14), location: 0.492),
            .init(color: shade.opacity(0.57 + bend * 0.17), location: 0.5),
            .init(color: shade.opacity(0.27 + bend * 0.10), location: 0.511),
            .init(color: shade.opacity(0.095 + bend * 0.09), location: 0.569),
            .init(color: .white.opacity(0.40), location: 0.725),
            .init(color: .clear, location: 1)
        ])
        ZStack(alignment: .leading) {
            if layout.spread {
                LinearGradient(colors: [.black.opacity(0.045), .clear,
                                    .white.opacity(0.12), .black.opacity(0.025)],
                           startPoint: .leading, endPoint: .trailing)
            }
            if layout.spread {
                edge(width: 1.5 + depth * stock)
            } else {
                FoldedMargin(depth: depth, fold: fold)
                    .frame(width: length, height: layout.crossLength)
            }
            if layout.spread {
                LinearGradient(gradient: binding, startPoint: .leading, endPoint: .trailing)
                    .frame(width: breadth)
                    .offset(x: layout.spine - breadth / 2)
                if relief > 0 {
                    // Stay inside the unprinted gutter, including on the rotated axis.
                    let width = 3 + 3 * CGFloat(relief)
                    let rim = LinearGradient(colors: [shade.opacity(0.32), .white.opacity(0.54),
                        shade.opacity(0.24), .white.opacity(0.36), .clear],
                        startPoint: .leading, endPoint: .trailing)
                        .frame(width: width).opacity(relief)
                    rim.scaleEffect(x: -1).offset(x: layout.spine - layout.foldInset - width)
                    rim.offset(x: layout.spine + layout.foldInset)
                }
            }
            let right = layout.spread ? 1.5 + (1 - depth) * stock
                : ReturnBend(width: length, depth: depth, fold: fold).remaining
            edge(width: right).scaleEffect(x: -1).offset(x: length - right)
        }
        .frame(width: length, height: layout.crossLength, alignment: .leading)
        .rotationEffect(.degrees(layout.stacked ? 90 : 0))
        .frame(width: layout.size.width, height: layout.size.height)
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }

    private func edge(width: CGFloat) -> some View {
        LinearGradient(colors: [.black.opacity(0.34), .white.opacity(0.2),
                                .black.opacity(0.19), .white.opacity(0.35),
                                .black.opacity(0.20), .white.opacity(0.32),
                                .black.opacity(0.10), .clear],
                       startPoint: .leading, endPoint: .trailing).frame(width: width)
    }
}

extension EnvironmentValues {
    @Entry var bindingFold: CGFloat = 1
}

/// Project nested sheet edges into the existing margin. The paper, its
/// printed texture, gestures and accessibility frames remain unscaled.
private struct FoldedMargin: View, Animatable {
    var depth: CGFloat
    var fold: CGFloat
    var animatableData: CGFloat {
        get { fold }
        set { fold = newValue }
    }

    var body: some View {
        Canvas { ctx, size in
            let section = ReturnBend(width: size.width, depth: depth, fold: fold)
            let r = section.radius, h = size.height
            guard r > 0, h > 2 * r else { return }
            let umber = Color.black
            // Offset is largest at the head and tail. The middle of the
            // back projects toward the viewer, with no sharp inflection.
            func rib(_ x: CGFloat) -> Path {
                let rise = section.setback(x)
                let bow = section.bow * max(0, 1 - x / r)
                var path = Path()
                path.move(to: CGPoint(x: x + bow, y: rise))
                path.addCurve(to: CGPoint(x: x + bow, y: h - rise),
                              control1: CGPoint(x: x - bow / 3, y: h * 0.28),
                              control2: CGPoint(x: x - bow / 3, y: h * 0.72))
                return path
            }
            // Cover in the two exposed crescents, with the paper edge
            // drawn along the projected arc rather than a straight bevel.
            var cover = rib(0)
            for i in 1...24 {
                let x = r * CGFloat(i) / 24
                let offset = section.bow * (1 - x / r)
                cover.addLine(to: CGPoint(x: x + offset, y: h - section.setback(x)))
            }
            cover.addLine(to: CGPoint(x: 0, y: h))
            cover.addLine(to: .zero)
            cover.addLine(to: CGPoint(x: r, y: 0))
            for i in (0..<24).reversed() {
                let x = r * CGFloat(i) / 24
                let offset = section.bow * (1 - x / r)
                cover.addLine(to: CGPoint(x: x + offset, y: section.setback(x)))
            }
            cover.closeSubpath()
            ctx.fill(cover, with: .color(umber.opacity(0.82)))
            let light = Gradient(stops: [
                .init(color: umber.opacity(0.73), location: 0),
                .init(color: umber.opacity(0.36), location: 0.16),
                .init(color: umber.opacity(0.11), location: 0.36),
                .init(color: .white.opacity(0.54), location: 0.54),
                .init(color: .white.opacity(0.15), location: 0.72),
                .init(color: umber.opacity(0.054), location: 0.87),
                .init(color: .clear, location: 1)
            ])
            ctx.fill(Path(CGRect(x: 0, y: 0, width: r, height: h)),
                     with: .linearGradient(light, startPoint: .zero, endPoint: CGPoint(x: r, y: 0)))
            // Fade in a new visible seam instead of changing the spacing
            // of every older one as a sheet lands or reverses.
            for i in 0..<10 {
                let x = 0.45 + CGFloat(i) * 0.87
                let alpha = Double(min(1, max(0, (section.stack - x) / 0.86)))
                guard alpha > 0 else { break }
                ctx.stroke(rib(x), with: .color(umber.opacity(0.41 * alpha)), lineWidth: 0.38)
                ctx.stroke(rib(x + 0.38), with: .color(.white.opacity(0.52 * alpha)), lineWidth: 0.34)
            }
            ctx.stroke(rib(section.stack), with: .color(umber.opacity(0.29)), lineWidth: 0.55)
        }
    }
}
