import RealityKit
import UIKit

/// Reusable bookcloth and foil artwork. Only the outward-facing spine
/// receives print. The side boards and page edges have their own geometry.
@MainActor
enum ArchiveBinding {
    struct Style {
        let print: PhysicallyBasedMaterial
        let board: RealityKit.Material
    }

    /// At most sixteen shared, linear visibility maps for the 200 fixed
    /// foreground spines. This leaves the dyes and the key light untouched.
    private static var occlusion = [GalleryPacking.Contact: TextureResource]()

    static func scalar(_ bytes: [UInt8], width: Int, height: Int) -> TextureResource? {
        guard bytes.count == width * height,
              let source = CGDataProvider(data: Data(bytes) as CFData),
              let image = CGImage(width: width, height: height, bitsPerComponent: 8,
                                  bitsPerPixel: 8, bytesPerRow: width, space: CGColorSpaceCreateDeviceGray(),
                                  bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.none.rawValue),
                                  provider: source, decode: nil, shouldInterpolate: true, intent: .defaultIntent)
        else { return nil }
        return try? TextureResource.generate(from: image, options: .init(semantic: .scalar))
    }

    static func placed(_ style: Style, contact: GalleryPacking.Contact) -> PhysicallyBasedMaterial {
        var ink = style.print
        if occlusion[contact] == nil {
            let width = 32, height = 64
            var bytes = [UInt8]()
            bytes.reserveCapacity(width * height)
            for row in 0..<height {
                let v = 1 - (Float(row) + 0.5) / Float(height)
                for column in 0..<width {
                    let u = (Float(column) + 0.5) / Float(width)
                    bytes.append(UInt8((255 * contact.exposure(u: u, height: v)).rounded()))
                }
            }
            occlusion[contact] = scalar(bytes, width: width, height: height)
        }
        if let map = occlusion[contact] {
            ink.ambientOcclusion = .init(texture: .init(map))
        }
        return ink
    }

    #if targetEnvironment(simulator)
    static var contactMapCount: Int { occlusion.count }
    #endif

    static func materials() -> [Style] {
        // Muted linen, graphite, blue-black buckram, slate and oxblood.
        let dyes: [UInt32] = [
            0x163444, 0x806143, 0x283c4a, 0xb9b3a3, 0x363d42,
            0x1d3037, 0x344d4a, 0x663d34, 0x969794, 0x172433,
            0x3d5261, 0x26323d, 0x453b36, 0x9e8a68, 0x394650,
            0x183839, 0x172c44, 0xc9bd9f, 0x523933, 0x242a32
        ]
        // Account for the wider projected middle of a curved back. When a
        // binding is reused, fit the impression nearest the reading position.
        var aspect = [Int: CGFloat]()
        for section in LibrarySection.allCases {
            let reserved = sampleBooks.filter { $0.address.section == section }.map { $0.address.slot }
            let row = GalleryPacking(section, slots: reserved)
            let outerFirst = row.books.sorted { abs($0.x) > abs($1.x) }
            for book in outerFirst where !reserved.contains(book.slot) {
                let id = section.binding(7 * book.slot + section.rawValue)
                let squeeze = (144.0 / 840.0) * 0.79 * CGFloat(book.height / book.width)
                aspect[id] = min(1.09, max(0.45, squeeze))
            }
        }
        return LibrarySection.bindings.enumerated().map { index, title in
            let rgb = dyes[(index * 37 + index / 6 + index * index / 17) % dyes.count]
            let base = UIColor(red: CGFloat((rgb >> 16) & 255) / 255,
                               green: CGFloat((rgb >> 8) & 255) / 255,
                               blue: CGFloat(rgb & 255) / 255, alpha: 1)
            let pale = ((rgb >> 8) & 255) > 120
            let ink = pale ? UIColor(red: 0.12, green: 0.16, blue: 0.2, alpha: 1)
                : UIColor(red: 0.96, green: 0.87, blue: 0.69, alpha: 1)
            var material = PhysicallyBasedMaterial()
            material.roughness = .init(floatLiteral: 0.56)
            if let image = binding(title, index: index, dye: base, ink: ink, fit: aspect[index] ?? 0.80),
               let texture = try? TextureResource.generate(from: image, options: .init(semantic: .color)) {
                material.baseColor = .init(texture: .init(texture))
            } else {
                material.baseColor = .init(tint: base)
            }
            BoundEdition.linen(&material)
            let board = SimpleMaterial(color: base, roughness: 0.71, isMetallic: false)
            return Style(print: material, board: board)
        }
    }

    static func plaque(for section: LibrarySection, label: String? = nil, motif: String = "") -> ModelEntity {
        let bounds = CGRect(x: 0, y: 0, width: 960, height: 148)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        let image = UIGraphicsImageRenderer(bounds: bounds, format: format).image { output in
            let c = output.cgContext
            let styles: [String: (String, UIColor)] = [
                "literature": ("text.quote", .systemOrange), "geography": ("mountain.2", .systemMint),
                "astronomy": ("sparkles", .systemCyan), "maps": ("globe.asia.australia", .systemTeal),
                "tech": ("cpu", .systemBlue), "science": ("atom", .systemGreen),
                "history": ("building.columns", .systemYellow), "inbox": ("tray", .systemGray)
            ]
            // Keep the same engraving across launches, renames and floor moves.
            let custom: [(String, UIColor)] = [
                ("leaf", .systemMint), ("moon.stars", .systemIndigo),
                ("diamond", .systemOrange), ("waveform", .systemTeal),
                ("sun.max", .systemYellow), ("hexagon", .systemCyan)
            ]
            let seed = motif.utf8.reduce(0) { ($0 * 31 + Int($1)) % 65521 }
            let style = styles[motif] ?? custom[seed % custom.count]
            #if targetEnvironment(simulator)
            if motif == "orbit-d05", ProcessInfo.processInfo.arguments.contains("-plaqueProof") {
                precondition(style.1.isEqual(UIColor.systemCyan) && UIImage(systemName: style.0) != nil)
                ArchiveAudit.record("D05-\(motif)-\(style.0)-cyan-\(label ?? "")")
            }
            #endif
            let accent = style.1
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
            if !motif.isEmpty {
                UIImage(systemName: style.0)?.withTintColor(accent, renderingMode: .alwaysOriginal)
                    .draw(in: CGRect(x: 59, y: 44, width: 60, height: 60))
            }
            glyph(section.code, center: 183, font: .monospacedSystemFont(ofSize: 88, weight: .medium), color: accent)
            c.setFillColor(accent.withAlphaComponent(0.65).cgColor)
            c.fill(CGRect(x: 265, y: 36, width: 3, height: 76))
            let title = label ?? section.title
            let count = CGFloat(title.count)
            let step = min(133, 590 / count)
            let font = UIFont.systemFont(ofSize: min(86, step * 0.78), weight: .medium)
            let cream = UIColor(red: 0.93, green: 0.89, blue: 0.78, alpha: 1)
            // The quotient gives a second stable cue independent of the six motifs.
            // Keep the inlay clear of the icon (y 44...104) and the outer rail.
            if !motif.isEmpty && styles[motif] == nil {
                let y: CGFloat = (seed / custom.count).isMultiple(of: 2) ? 17 : 111
                let mark = CGRect(x: 47, y: y, width: 84, height: 20)
                c.setFillColor(cream.cgColor)
                c.addPath(UIBezierPath(roundedRect: mark, cornerRadius: 8).cgPath)
                c.fillPath()
                c.setFillColor(accent.cgColor)
                c.fill(CGRect(x: 57, y: y + 15, width: 64, height: 5))
            }
            for (i, character) in title.enumerated() {
                let x = 590 + (CGFloat(i) - (count - 1) / 2) * step
                glyph(String(character), center: x, font: font, color: cream)
            }
        }
        #if targetEnvironment(simulator)
        if ["orbit-d05", "orbit-d14"].contains(motif), ProcessInfo.processInfo.arguments.contains("-twinProof") {
            let key = motif + "-" + String(section.rawValue)
            let url = FileManager.default.temporaryDirectory.appendingPathComponent("twin-" + key + ".png")
            try? image.pngData()?.write(to: url, options: .atomic)
            ArchiveAudit.record("twin-\(key)-\(label ?? "")")
        }
        #endif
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

    private static func binding(_ title: String, index: Int, dye: UIColor, ink: UIColor, fit: CGFloat) -> CGImage? {
        let bounds = CGRect(x: 0, y: 0, width: 144, height: 840)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 0.66
        format.opaque = true
        let image = UIGraphicsImageRenderer(bounds: bounds, format: format).image { output in
            let c = output.cgContext
            c.setFillColor(dye.cgColor)
            c.fill(bounds)
            BoundEdition.weave(bounds)
            let style = (index * 5 + index / 4) % 9
            func line(_ y: CGFloat, _ height: CGFloat, inset: CGFloat = 17) {
                c.setFillColor(ink.withAlphaComponent(0.76).cgColor)
                c.fill(CGRect(x: inset, y: y, width: bounds.width - 2 * inset, height: height))
            }
            func text(_ value: String, _ y: CGFloat, _ font: UIFont) {
                let s = value as NSString
                let a: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: ink]
                let width = s.size(withAttributes: a).width
                c.saveGState()
                c.translateBy(x: 72, y: y)
                c.scaleBy(x: fit, y: 1)
                s.draw(at: CGPoint(x: -width / 2, y: 0), withAttributes: a)
                c.restoreGState()
            }
            let pointSize: CGFloat = [47,60,51,55,45,52,56,48,57][style]
            let font = (index.isMultiple(of: 2) ? UIFont(name: "STSongti-SC-Bold", size: pointSize) : nil)
                ?? UIFont.systemFont(ofSize: pointSize, weight: .medium)
            let start = min(CGFloat(48 + 23 * style), 590 - CGFloat(title.count) * 63)
            if style == 2 || style == 5 { line(54, 3) }
            if style == 4 { line(68, 5) }
            for (i, glyph) in title.enumerated() {
                text(String(glyph), start + CGFloat(i) * 65, font)
            }
            switch style {
            case 0, 6:
                line(691, 2)
                line(699, 1)
            case 3:
                line(683, 10, inset: 0)
            case 5, 8:
                text("文", 639, .systemFont(ofSize: 34, weight: .regular))
                text("库", 683, .systemFont(ofSize: 34, weight: .regular))
            default: break
            }
            if style != 5 && style != 8 {
                text(String(format: "%03d", index + 1), style == 1 ? 683 : 740,
                     .monospacedDigitSystemFont(ofSize: 26, weight: .medium))
            }
            if style == 2 { line(784, 4) }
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
