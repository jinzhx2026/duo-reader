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
    let hinge: ReaderHinge
    let depth: CGFloat

    var body: some View {
        let bend = hinge.shadow(active: layout.fold != nil)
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
            edge(width: 1.5 + depth * stock)
            if layout.spread {
                LinearGradient(gradient: binding, startPoint: .leading, endPoint: .trailing)
                    .frame(width: breadth)
                    .offset(x: layout.spine - breadth / 2)
            }
            let right = 1.5 + (1 - depth) * stock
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
