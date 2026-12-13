import SwiftUI
import RealityKit

struct Shelf3DView: View {
    var onPick: (Book) -> Void
    @State private var zoom: Float = 0
    @State private var lastZoom: Float = 0
    @State private var pan: Float = 0
    @State private var lastPan: Float = 0
    var body: some View {
        ZStack {
            RealityView { content in
                content.camera = .virtual
                let root = Entity()
                root.name = "root"
                content.add(root)
                let cam = PerspectiveCamera()
                cam.name = "cam"
                cam.position = [0, 0.05, 2.65]
                root.addChild(cam)
                let light = DirectionalLight()
                light.light.intensity = 1800
                light.orientation = simd_quatf(angle: -0.7, axis: [1, 0.3, 0])
                root.addChild(light)
                let fill = PointLight()
                fill.light.intensity = 600
                fill.position = [0, 0.8, 1.2]
                root.addChild(fill)
                buildShelf(root: root)
            } update: { content in
                if let root = content.entities.first(where: { $0.name == "root" }),
                   let cam = root.findEntity(named: "cam") {
                    cam.position = [pan, 0.05, 2.65 - zoom]
                    cam.look(at: [pan * 0.6, 0, 0], from: cam.position, relativeTo: nil)
                }
            }
            .background(LinearGradient(colors: [Color(red:0.16,green:0.10,blue:0.06), Color(red:0.06,green:0.04,blue:0.02)], startPoint:.top, endPoint:.bottom))
            .gesture(MagnificationGesture()
                .onChanged { v in zoom = min(1.5, max(0, lastZoom + Float(v - 1))) }
                .onEnded { _ in lastZoom = zoom })
            .simultaneousGesture(DragGesture()
                .onChanged { v in pan = max(-0.9, min(0.9, lastPan - Float(v.translation.width) / 500)) }
                .onEnded { _ in lastPan = pan })
            VStack {
                Spacer()
                HStack(spacing: 10) {
                    ForEach(sampleBooks) { book in
                        Button(book.title) { onPick(book) }
                            .font(.footnote).foregroundColor(.white)
                            .padding(.horizontal, 10).padding(.vertical, 7)
                            .background(book.color.opacity(0.9)).cornerRadius(10)
                    }
                }
                Text("捏合推近 · 横拖沿弧面找书 · 点书名打开")
                    .font(.footnote).foregroundColor(.white.opacity(0.75))
                    .padding(8).background(Color.black.opacity(0.35)).cornerRadius(12)
                    .padding(.bottom, 16)
            }
        }
        .ignoresSafeArea()
    }
    func spineMaterial(row: Int, sample: Bool, color: UIColor) -> RealityKit.Material {
        if sample, let tex = try? TextureResource.load(named: "spine\(row).png") {
            var m = PhysicallyBasedMaterial()
            m.baseColor = .init(texture: .init(tex))
            m.roughness = .init(floatLiteral: 0.6)
            return m
        }
        return SimpleMaterial(color: color, roughness: 0.65, isMetallic: false)
    }
    func buildShelf(root: Entity) {
        let radius: Float = 2.2
        let wood = SimpleMaterial(color: UIColor(red:0.32,green:0.20,blue:0.11,alpha:1), roughness: 0.8, isMetallic: false)
        for row in 0..<4 {
            let y = Float(row) * 0.50 - 0.75
            for seg in -6...6 {
                let a = Float(seg) * 0.14
                let plank = ModelEntity(mesh: .generateBox(size: [0.34, 0.035, 0.30]), materials: [wood])
                plank.position = [sin(a) * radius, y, -cos(a) * radius + 2.2 - 0.55]
                plank.orientation = simd_quatf(angle: -a, axis: [0,1,0])
                root.addChild(plank)
            }
            for i in 0..<25 {
                let a = (Float(i) - 12) * 0.058
                let seed = row * 25 + i
                let palette: [UIColor] = [UIColor(red:0.45,green:0.32,blue:0.22,alpha:1),UIColor(red:0.30,green:0.36,blue:0.34,alpha:1),UIColor(red:0.38,green:0.26,blue:0.30,alpha:1),UIColor(red:0.50,green:0.44,blue:0.32,alpha:1),UIColor(red:0.26,green:0.30,blue:0.42,alpha:1)]
                let isSample = i == 12
                let color = isSample ? UIColor(sampleBooks[row].color) : palette[seed % palette.count]
                let h = 0.40 + Float((seed * 13) % 7) * 0.012
                let w = isSample ? 0.09 : 0.065 + Float((seed * 7) % 4) * 0.007
                let book = ModelEntity(mesh: .generateBox(size: [w, h, 0.24], cornerRadius: 0.008),
                                       materials: [spineMaterial(row: row, sample: isSample, color: color)])
                book.position = [sin(a) * radius, y + 0.02 + h / 2, -cos(a) * radius + 2.2 - 0.55]
                book.orientation = simd_quatf(angle: -a, axis: [0,1,0])
                root.addChild(book)
                if isSample {
                    let band = ModelEntity(mesh: .generateBox(size: [w + 0.004, 0.018, 0.245]),
                                           materials: [SimpleMaterial(color: UIColor(red:0.85,green:0.68,blue:0.38,alpha:1), roughness: 0.35, isMetallic: true)])
                    band.position = book.position + [0, h * 0.28, 0]
                    band.orientation = book.orientation
                    root.addChild(band)
                }
            }
        }
    }
}
