import RealityKit
import UIKit

/// The same printed board travels from the shelf into the opening transition.
/// The plate is a print on the cloth, not an image of a rendered book.
@MainActor
enum BoundEdition {
    private static let cloth = UIImage(named: "book_pattern_col1.jpg")
    private static let plates = UIImage(named: "EditionPlates.png")
    private static let roughness = try? TextureResource.load(named: "book_pattern_Rough.jpg",
                                                             options: .init(semantic: .scalar))
    private static let normal = try? TextureResource.load(named: "book_pattern_nor_gl.jpg",
                                                          options: .init(semantic: .normal))
    private static var boards: [String: UIImage] = [:]

    #if targetEnvironment(simulator)
    static var materialReport: String {
        let edges = UIImage(named: "book_pattern_page.jpg") != nil
        return "cloth=\(cloth != nil) normal=\(normal != nil) roughness=\(roughness != nil) edges=\(edges) plates=\(plates != nil)"
    }
    #endif

    static func linen(_ material: inout PhysicallyBasedMaterial) {
        if let normal { material.normal = .init(texture: .init(normal)) }
        if let roughness { material.roughness = .init(scale: 0.91, texture: .init(roughness)) }
    }

    static func bind(_ image: UIImage, fallback: UIColor) -> PhysicallyBasedMaterial {
        var material = PhysicallyBasedMaterial()
        material.baseColor = .init(tint: fallback)
        if let cg = image.cgImage,
           let map = try? TextureResource.generate(from: cg, options: .init(semantic: .color)) {
            material.baseColor = .init(texture: .init(map))
        }
        material.roughness = .init(floatLiteral: 0.62)
        linen(&material)
        return material
    }

    static func weave(_ bounds: CGRect) {
        let side = max(bounds.height, bounds.width)
        cloth?.draw(in: CGRect(x: 0, y: 0, width: side, height: side), blendMode: .luminosity, alpha: 0.39)
    }

    private static func printImage(size: CGSize, _ draw: (CGContext, CGRect) -> Void) -> UIImage {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        let bounds = CGRect(origin: .zero, size: size)
        return UIGraphicsImageRenderer(bounds: bounds, format: format).image { output in
            draw(output.cgContext, bounds)
        }
    }

    private static func type(_ text: String, center: CGFloat, top: CGFloat, size: CGFloat,
                             ink: UIColor, tracking: CGFloat = 0, title: Bool = false) {
        let f = title ? UIFont(name: "STSongti-SC-Bold", size: size) : nil
        let a: [NSAttributedString.Key: Any] = [.font: f ?? UIFont.systemFont(ofSize: size, weight: .medium),
                                                 .kern: tracking, .foregroundColor: ink]
        let s = text as NSString
        let w = s.size(withAttributes: a).width
        s.draw(at: CGPoint(x: center - (w - tracking) / 2, y: top), withAttributes: a)
    }

    static func jacket(_ book: Book) -> UIImage {
        if let board = boards[book.storageKey] { return board }
        let image = printImage(size: CGSize(width: 768, height: 1228)) { c, bounds in
            c.setFillColor(UIColor(book.color).cgColor)
            c.fill(bounds)
            weave(bounds)
            let foil = UIColor(red: 0.99, green: 0.91, blue: 0.73, alpha: 1)
            let frame = CGRect(x: 111, y: 85, width: 590, height: 590)
            c.setFillColor(UIColor.black.withAlphaComponent(0.48).cgColor)
            c.fill(frame.insetBy(dx: -4, dy: -4))
            if let plates {
                let i = book.address.section.rawValue
                let side = frame.width + 6
                c.saveGState()
                c.clip(to: frame)
                plates.draw(in: CGRect(x: frame.minX - 3 - CGFloat(i % 2) * side,
                                       y: frame.minY - 3 - CGFloat(i / 2) * side,
                                       width: 2 * side, height: 2 * side))
                c.restoreGState()
            }
            c.setStrokeColor(foil.withAlphaComponent(0.68).cgColor)
            c.setLineWidth(1.6)
            c.stroke(frame.insetBy(dx: -2, dy: -2))
            let mid = frame.midX
            type(String(book.title.prefix(12)), center: mid + 1, top: 734, size: min(114, 520 / CGFloat(max(1, min(12, book.title.count)))), ink: .black, tracking: 14, title: true)
            type(String(book.title.prefix(12)), center: mid, top: 731, size: min(114, 520 / CGFloat(max(1, min(12, book.title.count)))), ink: foil, tracking: 14, title: true)
            type(String(book.author.prefix(10)), center: mid, top: 924, size: 48, ink: foil, tracking: 12)
            c.setFillColor(foil.withAlphaComponent(0.72).cgColor)
            c.fill(CGRect(x: mid - 36, y: 1053, width: 72, height: 2))
            type("知树文库", center: mid, top: 1101, size: 28, ink: foil, tracking: 7)
            // Recessed joint, rolled turn-ins and a small turned edge.
            let light = UIColor.white.withAlphaComponent(0.21)
            let colors: [UIColor] = [.black.withAlphaComponent(0.6), light, .clear,
                .black.withAlphaComponent(0.46), light, .clear, .clear, light, .black.withAlphaComponent(0.68)]
            if let g = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: colors.map(\.cgColor) as CFArray,
                                  locations: [0,0.017,0.046,0.063,0.074,0.095,0.978,0.992,1]) {
                c.drawLinearGradient(g, start: .zero, end: CGPoint(x: bounds.width, y: 0), options: [])
            }
        }
        if book.owned == nil { boards[book.storageKey] = image }
        return image
    }

    /// Unit-height, unit-width convex spine in the local +Z direction.
    static func roundBack() -> MeshResource {
        let count = 20
        var points = [SIMD3<Float>](), normals = [SIMD3<Float>]()
        var uv = [SIMD2<Float>](), triangles = [UInt32]()
        for i in 0...count {
            let p = SpineProfile(Float(i) / Float(count))
            for j: Float in [0,1] {
                points.append([p.x, j - 0.5, p.z])
                normals.append([p.nx, 0, p.nz])
                uv.append([p.s, j])
            }
            if i > 0 {
                let a = UInt32(2 * (i - 1))
                triangles += [a,a+2,a+3, a,a+3,a+1]
            }
        }
        // Stitch the top and bottom of the rolled cloth back to the boards.
        for sign: Float in [-1,1] {
            let center = UInt32(points.count)
            points.append([0, sign * 0.5, 0])
            normals.append([0,sign,0])
            uv.append([0.5, sign > 0 ? 1 : 0])
            for i in 0...count {
                let p = SpineProfile(Float(i) / Float(count))
                points.append([p.x, sign * 0.5, p.z])
                normals.append([0,sign,0])
                uv.append([p.s, sign > 0 ? 0.995 : 0.005])
                if i > 0 {
                    let k = center + UInt32(i)
                    triangles += sign > 0 ? [center,k,k+1] : [center,k+1,k]
                }
            }
        }
        var m = MeshDescriptor(name: "Cloth binding")
        m.positions = .init(points)
        m.normals = .init(normals)
        m.textureCoordinates = .init(uv)
        m.primitives = .triangles(triangles)
        return (try? MeshResource.generate(from: [m])) ?? .generatePlane(width: 1, height: 1)
    }

    static func spine(_ book: Book) -> PhysicallyBasedMaterial {
        let image = printImage(size: CGSize(width: 256, height: 1024)) { c, bounds in
            c.setFillColor(UIColor(book.color).cgColor)
            c.fill(bounds)
            weave(bounds)
            let foil = UIColor(red: 0.99, green: 0.92, blue: 0.76, alpha: 1)
            c.translateBy(x: 128, y: 0)
            c.scaleBy(x: 0.84, y: 1)
            c.translateBy(x: -128, y: 0)
            for (i, ch) in book.title.prefix(5).enumerated() {
                type(String(ch), center: 128, top: 116 + 107 * CGFloat(i), size: 91, ink: foil, title: true)
            }
            for (i, ch) in book.author.prefix(4).enumerated() {
                type(String(ch), center: 128, top: 623 + 53 * CGFloat(i), size: 40, ink: foil)
            }
            c.setFillColor(foil.cgColor)
            c.fill(CGRect(x: 91, y: 852, width: 74, height: 3))
            type(book.address.number, center: 128, top: 886, size: 35, ink: foil)
        }
        return bind(image, fallback: UIColor(book.color))
    }

    static func leaves() -> PhysicallyBasedMaterial {
        let image = printImage(size: CGSize(width: 256, height: 1024)) { c, bounds in
            c.setFillColor(UIColor(red: 0.91, green: 0.88, blue: 0.79, alpha: 1).cgColor)
            c.fill(bounds)
            // Sample a single block in the scanned edges. The grain runs
            // between the boards, across the thickness of the text block.
            c.translateBy(x: bounds.width, y: 0)
            c.rotate(by: .pi / 2)
            UIImage(named: "book_pattern_page.jpg")?.draw(in: CGRect(x: -125, y: -543, width: 1270, height: 1460),
                                                         blendMode: .multiply, alpha: 0.62)
        }
        var m = PhysicallyBasedMaterial()
        m.roughness = .init(floatLiteral: 0.94)
        if let cg = image.cgImage, let map = try? TextureResource.generate(from: cg, options: .init(semantic: .color)) {
            m.baseColor = .init(texture: .init(map))
        }
        return m
    }
}
