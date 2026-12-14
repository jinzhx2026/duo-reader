import RealityKit
import UIKit

/// Reusable bookcloth and foil artwork. Only the outward-facing spine
/// receives print. The side boards and page edges have their own geometry.
@MainActor
enum ArchiveBinding {
    struct Style {
        let print: RealityKit.Material
        let board: RealityKit.Material
    }

    static func materials() -> [Style] {
        // Muted linen, graphite, blue-black buckram, slate and oxblood.
        let dyes: [UInt32] = [
            0x163444, 0x806143, 0x283c4a, 0xb9b3a3, 0x363d42,
            0x1d3037, 0x344d4a, 0x663d34, 0x969794, 0x172433,
            0x3d5261, 0x26323d, 0x453b36, 0x9e8a68, 0x394650,
            0x183839, 0x172c44, 0xc9bd9f, 0x523933, 0x242a32
        ]
        return LibrarySection.bindings.enumerated().map { index, title in
            let rgb = dyes[index % dyes.count]
            let base = UIColor(red: CGFloat((rgb >> 16) & 255) / 255,
                               green: CGFloat((rgb >> 8) & 255) / 255,
                               blue: CGFloat(rgb & 255) / 255, alpha: 1)
            let pale = ((rgb >> 8) & 255) > 120
            let ink = pale ? UIColor(red: 0.12, green: 0.16, blue: 0.2, alpha: 1)
                : UIColor(red: 0.96, green: 0.87, blue: 0.69, alpha: 1)
            var material = PhysicallyBasedMaterial()
            material.roughness = .init(floatLiteral: 0.56)
            if let image = binding(title, index: index, dye: base, ink: ink),
               let texture = try? TextureResource.generate(from: image, options: .init(semantic: .color)) {
                material.baseColor = .init(texture: .init(texture))
            } else {
                material.baseColor = .init(tint: base)
            }
            let board = SimpleMaterial(color: base, roughness: 0.71, isMetallic: false)
            return Style(print: material, board: board)
        }
    }

    static func plaque(for section: LibrarySection) -> ModelEntity {
        let bounds = CGRect(x: 0, y: 0, width: 960, height: 148)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        let image = UIGraphicsImageRenderer(bounds: bounds, format: format).image { output in
            let c = output.cgContext
            let accent = UIColor(red: 0.64, green: 0.86, blue: 0.93, alpha: 1)
            c.setFillColor(UIColor(red: 0.045, green: 0.081, blue: 0.108, alpha: 1).cgColor)
            c.fill(bounds)
            c.setStrokeColor(accent.withAlphaComponent(0.64).cgColor)
            c.setLineWidth(2)
            c.stroke(bounds.insetBy(dx: 8, dy: 8))
            for x in [34, 916] {
                c.setFillColor(accent.cgColor)
                c.fillEllipse(in: CGRect(x: x, y: 69, width: 10, height: 10))
            }
            // The monospaced Latin fallback and a CJK face have different
            // advances. Keep both the rail fasteners and the border clear.
            func glyph(_ value: String, center x: CGFloat, font: UIFont, color: UIColor) {
                let ink: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: color]
                let text = value as NSString
                let size = text.size(withAttributes: ink)
                let anchor = CGPoint(x: x - size.width / 2, y: bounds.midY - size.height / 2)
                text.draw(at: anchor, withAttributes: ink)
            }
            glyph(section.code, center: 156, font: .monospacedSystemFont(ofSize: 88, weight: .medium), color: accent)
            c.setFillColor(accent.withAlphaComponent(0.65).cgColor)
            c.fill(CGRect(x: 265, y: 36, width: 3, height: 76))
            let count = CGFloat(section.title.count)
            let step = min(133, 590 / count)
            let font = UIFont.systemFont(ofSize: min(86, step * 0.78), weight: .medium)
            let cream = UIColor(red: 0.93, green: 0.89, blue: 0.78, alpha: 1)
            for (i, character) in section.title.enumerated() {
                let x = 590 + (CGFloat(i) - (count - 1) / 2) * step
                glyph(String(character), center: x, font: font, color: cream)
            }
        }
        var ink = UnlitMaterial(color: .darkGray)
        if let cg = image.cgImage,
           let texture = try? TextureResource.generate(from: cg, options: .init(semantic: .color)) {
            ink.color = .init(tint: .white, texture: .init(texture))
        }
        let plate = ModelEntity(mesh: .generatePlane(width: 1.56, height: 0.24), materials: [ink])
        plate.name = "section-" + section.code
        return plate
    }

    static func paperEdge() -> PhysicallyBasedMaterial {
        let bounds = CGRect(x: 0, y: 0, width: 128, height: 512)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        let image = UIGraphicsImageRenderer(bounds: bounds, format: format).image { output in
            let c = output.cgContext
            c.setFillColor(UIColor(red: 0.12, green: 0.10, blue: 0.086, alpha: 1).cgColor)
            c.fill(bounds)
            for x in 11..<117 {
                let a = 0.52 + Double((x * 71 % 31)) * 0.007
                c.setFillColor(UIColor(red: a, green: a * 0.93, blue: a * 0.81, alpha: 1).cgColor)
                c.fill(CGRect(x: x, y: 16, width: 1, height: 480))
            }
            let shade = [UIColor.black.withAlphaComponent(0.77), .clear,
                         UIColor.black.withAlphaComponent(0.16), .clear,
                         UIColor.black.withAlphaComponent(0.73)]
            if let g = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(),
                                  colors: shade.map { $0.cgColor } as CFArray,
                                  locations: [0, 0.16, 0.45, 0.79, 1]) {
                c.drawLinearGradient(g, start: .zero, end: CGPoint(x: 128, y: 0), options: [])
            }
        }
        var material = PhysicallyBasedMaterial()
        material.roughness = .init(floatLiteral: 0.89)
        if let cg = image.cgImage,
           let texture = try? TextureResource.generate(from: cg, options: .init(semantic: .color)) {
            material.baseColor = .init(texture: .init(texture))
        }
        return material
    }

    private static func binding(_ title: String, index: Int, dye: UIColor, ink: UIColor) -> CGImage? {
        let bounds = CGRect(x: 0, y: 0, width: 144, height: 840)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        let image = UIGraphicsImageRenderer(bounds: bounds, format: format).image { output in
            let c = output.cgContext
            c.setFillColor(dye.cgColor)
            c.fill(bounds)
            // Thread density is fixed in book coordinates and filtered by the texture sampler.
            for x in stride(from: 0, to: 144, by: 3) {
                c.setFillColor(UIColor.white.withAlphaComponent(x % 4 == 0 ? 0.072 : 0.03).cgColor)
                c.fill(CGRect(x: x, y: 0, width: 1, height: 840))
            }
            for y in stride(from: 0, to: 840, by: 3) {
                c.setFillColor(UIColor.black.withAlphaComponent(y % 5 == 0 ? 0.13 : 0.06).cgColor)
                c.fill(CGRect(x: 0, y: y, width: 144, height: 1))
            }
            let style = index % 4
            func line(_ y: CGFloat, _ height: CGFloat, inset: CGFloat = 17) {
                c.setFillColor(ink.withAlphaComponent(0.76).cgColor)
                c.fill(CGRect(x: inset, y: y, width: bounds.width - 2 * inset, height: height))
            }
            func text(_ value: String, _ y: CGFloat, _ font: UIFont) {
                let s = value as NSString
                let a: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: ink]
                let width = s.size(withAttributes: a).width
                s.draw(at: CGPoint(x: 72 - width / 2, y: y), withAttributes: a)
            }
            let pointSize: CGFloat = style == 1 ? 62 : 54
            let font = (index.isMultiple(of: 2) ? UIFont(name: "STSongti-SC-Bold", size: pointSize) : nil)
                ?? UIFont.systemFont(ofSize: pointSize, weight: .medium)
            let start = min(CGFloat(92 + 35 * style), 590 - CGFloat(title.count) * 63)
            if style != 1 { line(54, 3) }
            if style == 0 { line(62, 1) }
            for (i, glyph) in title.enumerated() {
                text(String(glyph), start + CGFloat(i) * 65, font)
            }
            if style == 2 {
                c.setLineWidth(2)
                c.setStrokeColor(ink.withAlphaComponent(0.68).cgColor)
                for n in 0..<5 {
                    c.strokeEllipse(in: CGRect(x: 27, y: 605 + n * 8, width: 90, height: 66))
                }
            } else if style == 3 {
                line(656, 22, inset: 0)
                line(686, 4, inset: 0)
            } else {
                line(695, 2)
            }
            text(String(format: "%03d", index + 1), 731, .monospacedDigitSystemFont(ofSize: 29, weight: .medium))
            line(790, style == 1 ? 6 : 2)
            // Rounded binding edges, recessed hinge lines and wear in the cloth.
            let tones: [UIColor] = [UIColor.black.withAlphaComponent(0.8), .clear, UIColor.white.withAlphaComponent(0.13),
                         .clear, UIColor.black.withAlphaComponent(0.25), UIColor.black.withAlphaComponent(0.68)]
            let stops: [CGFloat] = [0, 0.09, 0.20, 0.50, 0.89, 1]
            if let shade = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(),
                                      colors: tones.map { $0.cgColor } as CFArray, locations: stops) {
                c.drawLinearGradient(shade, start: .zero, end: CGPoint(x: 144, y: 0), options: [])
            }
            for x in [7, 134] {
                c.setFillColor(UIColor.black.withAlphaComponent(0.42).cgColor)
                c.fill(CGRect(x: x, y: 2, width: 3, height: 836))
            }
        }
        return image.cgImage
    }
}
