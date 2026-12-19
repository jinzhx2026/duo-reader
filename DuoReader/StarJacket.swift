import RealityKit
import UIKit

/// An empty, double-hinged dust jacket. No Book, InputTarget or collision shape.
@MainActor
enum StarJacket {
    static let prefix = "jacket|"
    private static let half: Float = 0.097
    private static let leaf = MeshResource.generatePlane(width: half, height: 1)
    private static let edge = MeshResource.generateBox(size: [0.005, 1, 0.028])
    private static var inks: [Int: UnlitMaterial] = [:]

    static func make(row: Int, slot: Int, base: Float, radius: Float) -> Entity {
        let node = Entity()
        node.name = prefix + String(row) + "|" + String(slot)
        let variant = (slot / 3 + row * 2) % 6
        let heights: [Float] = [0.328, 0.384, 0.351, 0.398, 0.362, 0.314]
        let height = heights[variant]
        node.position = [Float(slot - 25) * 0.083, base + height/2, -radius + 0.113]
        let foil = SimpleMaterial(color: UIColor(red: 0.54, green: 0.39, blue: 0.21, alpha: 1),
                                  roughness: 0.36, isMetallic: true)
        for side: Float in [-1,1] {
            let hinge = Entity()
            hinge.name = side < 0 ? "left" : "right"
            hinge.position.x = side * half
            let panel = ModelEntity(mesh: leaf, materials: [ink(variant, right: side > 0)])
            panel.position.x = -side * half/2
            panel.scale.y = height
            let rib = ModelEntity(mesh: edge, materials: [foil])
            rib.position.z = -0.013
            rib.scale.y = height
            hinge.addChild(panel)
            hinge.addChild(rib)
            node.addChild(hinge)
        }
        open(node, fraction: 0)
        return node
    }

    static func open(_ node: Entity, fraction: Float) {
        for hinge in node.children {
            let side: Float = hinge.name == "left" ? -1 : 1
            hinge.orientation = simd_quatf(angle: -side * (0.09 + 1.43 * fraction), axis: [0,1,0])
        }
        node.components.set(OpacityComponent(opacity: 0.76 * (1 - fraction)))
    }

    /// Each half is drawn from the same coordinate space, so the orbit crosses the seam.
    private static func ink(_ variant: Int, right: Bool) -> UnlitMaterial {
        let key = variant * 2 + (right ? 1 : 0)
        if let saved = inks[key] { return saved }
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        let renderer = UIGraphicsImageRenderer(size: CGSize(width: 128, height: 480), format: format)
        let image = renderer.image { context in
            let c = context.cgContext
            if right { c.translateBy(x: -128, y: 0) }
            let hues: [CGFloat] = [0.53,0.60,0.49,0.65,0.56,0.51]
            let tone = UIColor(hue: hues[variant],
                               saturation: 0.67, brightness: 0.35, alpha: 1)
            let night = UIColor(red: 0.012, green: 0.046, blue: 0.103, alpha: 1)
            let gold = UIColor(red: 0.96, green: 0.78, blue: 0.48, alpha: 1)
            let ice = UIColor(red: 0.52, green: 0.89, blue: 0.98, alpha: 1)
            if let gradient = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(),
                                         colors: [tone.cgColor, night.cgColor, tone.cgColor] as CFArray,
                                         locations: [0, 0.63, 1]) {
                c.drawLinearGradient(gradient, start: .zero, end: CGPoint(x: 256, y: 480), options: [])
            }
            c.setLineWidth(3)
            c.setStrokeColor(gold.withAlphaComponent(0.68).cgColor)
            c.stroke(CGRect(x: 12, y: 12, width: 232, height: 456))
            c.setLineWidth(1.5)
            c.setStrokeColor(ice.withAlphaComponent(0.64).cgColor)
            c.stroke(CGRect(x: 21, y: 21, width: 214, height: 438))
            for y in [48, 432] {
                c.fillColorBand(gold.cgColor, y: CGFloat(y))
            }
            c.translateBy(x: 128, y: 240)
            c.rotate(by: CGFloat(variant) * 0.42 - 0.96)
            c.strokeEllipse(in: CGRect(x: -86, y: -86, width: 172, height: 172))
            c.setLineWidth(3)
            c.strokeEllipse(in: CGRect(x: -92, y: -36, width: 184, height: 72))
            c.setFillColor(gold.cgColor)
            c.fillEllipse(in: CGRect(x: -12, y: -12, width: 24, height: 24))
            c.fillEllipse(in: CGRect(x: 76, y: -21, width: 14, height: 14))
            c.setFillColor(ice.cgColor)
            for i in 0..<22 {
                let x = CGFloat((i * 77 + variant * 15) % 181 - 90)
                let y = CGFloat((i * 31 + variant * 21) % 179 - 89)
                if x*x + y*y < 6400 { c.fillEllipse(in: CGRect(x: x, y: y, width: 4, height: 4)) }
            }
        }
        var material = UnlitMaterial(color: toneFallback)
        if let pixels = image.cgImage,
           let texture = try? TextureResource.generate(from: pixels, options: .init(semantic: .color)) {
            material.color = .init(tint: .white, texture: .init(texture))
        }
        inks[key] = material
        return material
    }

    private static let toneFallback = UIColor(red: 0.06, green: 0.20, blue: 0.26, alpha: 1)
}

private extension CGContext {
    func fillColorBand(_ color: CGColor, y: CGFloat) {
        setFillColor(color)
        for i in -2...2 {
            let size: CGFloat = i == 0 ? 10 : 4
            fillEllipse(in: CGRect(x: 128 + CGFloat(i) * 18 - size/2, y: y - size/2, width: size, height: size))
        }
    }
}
