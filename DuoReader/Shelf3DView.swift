import SwiftUI
import RealityKit

// 图书馆弧面书架（验收第 2 项）。
// 借鉴原理（未移植源码）：React Bits Dome/Circular Gallery 的弧面聚焦
// （中心正对、边缘弯离）与 Aceternity Spotlight 的径向衰减
// （中心亮、向外渐隐）→ RealityKit 原生：书脊按弧角压暗、
// 暖色 SpotLight 锥光打中心、背板/立柱让书架接地融入背景。
// 接地借 Apple RealityKit grounding shadow 原理：地板+双层台阶+
// 接触阴影承接书架，相机略抬俯视露出地面，书架不再悬浮。
struct Shelf3DView: View {
    var onPick: (Book) -> Void
    // 宽幅适配（内屏 951×669，宽高比≈1.42）：借 React Bits
    // Dome/Dolly Gallery「垂直 FOV 固定、按高度适配主体」原理——
    // 宽幅时水平视野变宽、书架相对变小、地板占比过大，故相机
    // 按宽高比插值拉近并抬高注视点，书架重新占满高度。
    var aspect: CGFloat = 0.69
    var selected: Book?
    var flight: Float = 0
    private var wideT: Float { min(1, max(0, Float((aspect - 0.85) / 0.57))) }
    private var camZ: Float { 3.35 - 1.05 * wideT }
    private var camY: Float { 0.34 - 0.18 * wideT }
    private var lookY: Float { -0.20 + 0.22 * wideT }
    @State private var zoom: Float = 0
    @State private var lastZoom: Float = 0
    @State private var pan: Float = 0
    @State private var lastPan: Float = 0
    @State private var orbit: Float = 0
    @State private var lastOrbit: Float = 0
    // -shelfdemo 脚本化演示（验收第 2 项捏合缩放/拖拽旋转取证）：
    // 借 Anime.js timeline 分段编排原理（MIT，仅借原理）——8 秒循环
    // 捏合推近→右拖→左拖→复位，确定性驱动同一 zoom/pan 相机参数，
    // 供 CI 分段取帧对照书名可读性；静态帧不证手势，须多帧对照。
    private var shelfDemo: Bool { ProcessInfo.processInfo.arguments.contains("-shelfdemo") }
    private func demoPose(_ elapsed: TimeInterval) -> (zoom: Float, pan: Float) {
        let t = Float(elapsed.truncatingRemainder(dividingBy: 8))
        func smooth(_ x: Float) -> Float { let c = min(1, max(0, x)); return c * c * (3 - 2 * c) }
        switch t {
        case ..<2: return (1.15 * smooth(t / 2), 0)
        case ..<4: return (1.15, 0.65 * smooth((t - 2) / 2))
        case ..<6: return (1.15, 0.65 - 1.3 * smooth((t - 4) / 2))
        default: return (1.15 * (1 - smooth((t - 6) / 2)), -0.65 * (1 - smooth((t - 6) / 2)))
        }
    }
    var body: some View {
        Group {
            if shelfDemo {
                DemoTimeline { elapsed in
                    let pose = demoPose(elapsed)
                    shelfView(effZoom: pose.zoom, effPan: pose.pan, yaw: pose.pan * 0.52)
                }
            } else {
                shelfView(effZoom: zoom, effPan: pan, yaw: orbit)
                    .gesture(MagnificationGesture()
                        .onChanged { v in zoom = min(1.5, max(0, lastZoom + Float(v - 1))) }
                        .onEnded { _ in lastZoom = zoom })
                    .simultaneousGesture(DragGesture()
                        .onChanged { v in pan = max(-0.9, min(0.9, lastPan - Float(v.translation.width) / 500)) }
                        .onEnded { _ in lastPan = pan })
                    .simultaneousGesture(RotationGesture()
                        .onChanged { v in orbit = min(0.55, max(-0.55, lastOrbit + Float(v.radians))) }
                        .onEnded { _ in lastOrbit = orbit })
            }
        }
    }
    private func shelfView(effZoom: Float, effPan: Float, yaw: Float) -> some View {
        ZStack {
            RealityView { content in
                content.camera = .virtual
                let root = Entity()
                root.name = "root"
                content.add(root)
                let cam = PerspectiveCamera()
                cam.name = "cam"
                cam.position = [0, camY, camZ]
                root.addChild(cam)
                let light = DirectionalLight()
                light.light.intensity = 1100
                light.light.color = UIColor(red: 1.0, green: 0.92, blue: 0.80, alpha: 1)
                light.orientation = simd_quatf(angle: -0.7, axis: [1, 0.3, 0])
                root.addChild(light)
                // Spotlight 锥光：中心样本书最亮，边缘自然衰减
                let spot = SpotLight()
                spot.light.color = UIColor(red: 1.0, green: 0.88, blue: 0.70, alpha: 1)
                spot.light.intensity = 7800
                spot.light.innerAngleInDegrees = 17
                spot.light.outerAngleInDegrees = 42
                spot.light.attenuationRadius = 9
                spot.position = [0, 1.9, 2.3]
                root.addChild(spot)
                spot.look(at: [0, 0.05, 0], from: spot.position, relativeTo: nil)
                // 青色侧光与背景科幻光带呼应，给书脊轮廓光
                let rim = PointLight()
                rim.light.color = UIColor(red: 0.35, green: 0.85, blue: 1.0, alpha: 1)
                rim.light.intensity = 320
                rim.light.attenuationRadius = 6
                rim.position = [-1.7, 0.5, 1.5]
                root.addChild(rim)
                let fill = PointLight()
                fill.light.intensity = 420
                fill.light.attenuationRadius = 7
                fill.position = [0.9, 0.7, 1.4]
                root.addChild(fill)
                LibraryHall.install(in: root)
                buildShelf(root: root)
            } update: { content in
                if let root = content.entities.first(where: { $0.name == "root" }),
                   let cam = root.findEntity(named: "cam") {
                    let distance = max(1.35, camZ - effZoom + 0.55)
                    cam.position = [effPan + sin(yaw) * distance, camY, cos(yaw) * distance - 0.55]
                    cam.look(at: [effPan * 0.6, lookY, -0.55], from: cam.position, relativeTo: nil)
                    if let selected, let volume = root.findEntity(named: selected.storageKey) {
                        ShelfVolume.position(volume, in: root, camera: cam, progress: flight)
                    }
                }
            }
            .simultaneousGesture(TapGesture().targetedToAnyEntity().onEnded { hit in
                guard let book = sampleBooks.first(where: { $0.storageKey == hit.entity.name }) else { return }
                onPick(book)
            })
        }
        .ignoresSafeArea()
    }

    func pbr(_ color: UIColor, roughness: Float, clearcoat: Float = 0) -> PhysicallyBasedMaterial {
        var m = PhysicallyBasedMaterial()
        m.baseColor = .init(tint: color)
        m.roughness = .init(floatLiteral: roughness)
        m.metallic = .init(floatLiteral: 0)
        if clearcoat > 0 {
            m.clearcoat = .init(floatLiteral: clearcoat)
            m.clearcoatRoughness = .init(floatLiteral: 0.35)
        }
        return m
    }

    // 书脊写实化（借程序化书架生成器的自然变化原理：每本粗糙度/
    // 清漆/明度按种子确定性变化，布面与皮面反光不同，破除整排
    // 同一材质的塑料感；仅借原理，未移植任何源码/资产）
    func spineMaterial(row: Int, sample: Bool, color: UIColor, seed: Int) -> RealityKit.Material {
        if sample, let tex = try? TextureResource.load(named: "spine\(row).png") {
            var m = PhysicallyBasedMaterial()
            m.baseColor = .init(texture: .init(tex))
            m.roughness = .init(floatLiteral: 0.5)
            m.clearcoat = .init(floatLiteral: 0.3)
            m.clearcoatRoughness = .init(floatLiteral: 0.3)
            return m
        }
        let rough = 0.45 + Float((seed * 17) % 7) * 0.05      // 0.45–0.75
        let coat = Float((seed * 23) % 6) * 0.05              // 0–0.25
        let lift = CGFloat(0.88 + Float((seed * 29) % 5) * 0.05) // 明度 0.88–1.08
        var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, al: CGFloat = 0
        color.getRed(&r, green: &g, blue: &b, alpha: &al)
        let varied = UIColor(red: min(1, r * lift), green: min(1, g * lift),
                             blue: min(1, b * lift), alpha: al)
        return pbr(varied, roughness: rough, clearcoat: coat)
    }

    // Spotlight 径向衰减的静态等价：离中心越远书脊越暗
    func shaded(_ c: UIColor, angle a: Float) -> UIColor {
        let t = min(1, abs(a) / 0.60)
        let f = CGFloat(1 - 0.50 * t * t)
        var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, al: CGFloat = 0
        c.getRed(&r, green: &g, blue: &b, alpha: &al)
        return UIColor(red: r * f, green: g * f, blue: b * f, alpha: al)
    }

    func buildShelf(root: Entity) {
        let radius: Float = 2.2
        let zBase: Float = 2.2 - 0.55
        func arcPos(_ a: Float, _ r: Float, _ y: Float) -> SIMD3<Float> {
            [sin(a) * r, y, -cos(a) * r + zBase]
        }
        let wood = pbr(UIColor(red: 0.23, green: 0.14, blue: 0.08, alpha: 1), roughness: 0.68, clearcoat: 0.15)
        let backWood = pbr(UIColor(red: 0.10, green: 0.07, blue: 0.05, alpha: 1), roughness: 0.85)
        let trim = SimpleMaterial(color: UIColor(red: 0.20, green: 0.75, blue: 0.85, alpha: 1), roughness: 0.3, isMetallic: true)
        let pages = pbr(UIColor(red: 0.82, green: 0.76, blue: 0.63, alpha: 1), roughness: 0.9)
        let shadowMat = pbr(UIColor(red: 0.02, green: 0.015, blue: 0.01, alpha: 1), roughness: 1)

        // 地面接地：反光地板向相机延伸 + 双层弧形台阶承接底座 +
        // 台阶外接触阴影（grounding shadow 原理的静态等价）
        // 地板延伸至屏底并压暗：全屏底衬下前缘出画，不再切硬横线
        let floorMat = pbr(UIColor(red: 0.035, green: 0.045, blue: 0.06, alpha: 1), roughness: 0.42, clearcoat: 0.35)
        let floor = ModelEntity(mesh: .generateBox(size: [7.5, 0.05, 5.2]), materials: [floorMat])
        floor.position = [0, -0.99, 1.05]
        root.addChild(floor)
        var contactMat = PhysicallyBasedMaterial()
        contactMat.baseColor = .init(tint: UIColor(red: 0, green: 0, blue: 0, alpha: 1))
        contactMat.roughness = .init(floatLiteral: 1)
        contactMat.blending = .transparent(opacity: 0.45)
        for seg in -6...6 {
            let a = Float(seg) * 0.115
            let shadow = ModelEntity(mesh: .generateBox(size: [0.32, 0.004, 1.15]), materials: [contactMat])
            shadow.position = arcPos(a, radius - 0.10, -0.962)
            shadow.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
            root.addChild(shadow)
            let step2 = ModelEntity(mesh: .generateBox(size: [0.30, 0.06, 0.88]), materials: [backWood])
            step2.position = arcPos(a, radius - 0.06, -0.945)
            step2.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
            root.addChild(step2)
            let step1 = ModelEntity(mesh: .generateBox(size: [0.30, 0.06, 0.64]), materials: [wood])
            step1.position = arcPos(a, radius - 0.03, -0.885)
            step1.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
            root.addChild(step1)
            // 台阶前缘青色光带，与层板光带/背景光带同色系
            let edge = ModelEntity(mesh: .generateBox(size: [0.30, 0.010, 0.014]), materials: [trim])
            edge.position = arcPos(a, radius - 0.505, -0.918)
            edge.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
            root.addChild(edge)
        }
        // 地面导光线：两道青光向书架汇聚，强化地面纵深
        for x in [Float(-0.95), Float(0.95)] {
            let guide = ModelEntity(mesh: .generateBox(size: [0.018, 0.006, 2.6]), materials: [trim])
            guide.position = [x, -0.962, 1.15]
            root.addChild(guide)
        }

        // 背板承接前景光影，与远处回廊形成遮挡
        for seg in -5...5 {
            let a = Float(seg) * 0.115
            let panel = ModelEntity(mesh: .generateBox(size: [0.30, 2.02, 0.04]), materials: [backWood])
            panel.position = arcPos(a, radius + 0.17, 0.20)
            panel.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
            root.addChild(panel)
        }
        // 两端立柱 + 顶檐/底座，书架成为完整家具
        for side in [-1, 1] {
            let a = Float(side) * 0.615
            let post = ModelEntity(mesh: .generateBox(size: [0.055, 2.02, 0.38]), materials: [wood])
            post.position = arcPos(a, radius, 0.20)
            post.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
            root.addChild(post)
        }
        for y in [Float(1.23), Float(-0.83)] {
            for seg in -5...5 {
                let a = Float(seg) * 0.115
                let cap = ModelEntity(mesh: .generateBox(size: [0.30, 0.05, 0.40]), materials: [wood])
                cap.position = arcPos(a, radius, y)
                cap.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
                root.addChild(cap)
            }
        }

        let palette: [UIColor] = [
            UIColor(red: 0.42, green: 0.20, blue: 0.18, alpha: 1),
            UIColor(red: 0.16, green: 0.32, blue: 0.30, alpha: 1),
            UIColor(red: 0.18, green: 0.24, blue: 0.42, alpha: 1),
            UIColor(red: 0.52, green: 0.40, blue: 0.20, alpha: 1),
            UIColor(red: 0.30, green: 0.34, blue: 0.18, alpha: 1),
            UIColor(red: 0.36, green: 0.24, blue: 0.36, alpha: 1),
            UIColor(red: 0.45, green: 0.30, blue: 0.20, alpha: 1),
            UIColor(red: 0.24, green: 0.28, blue: 0.34, alpha: 1),
        ]
        for row in 0..<4 {
            let y = Float(row) * 0.47 - 0.705
            let plankTop = y + 0.02
            for seg in -5...5 {
                let a = Float(seg) * 0.115
                let plank = ModelEntity(mesh: .generateBox(size: [0.30, 0.04, 0.36]), materials: [wood])
                plank.position = arcPos(a, radius, y)
                plank.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
                root.addChild(plank)
                // 层板前缘青色光带，与背景科幻光带同色系
                let strip = ModelEntity(mesh: .generateBox(size: [0.30, 0.008, 0.012]), materials: [trim])
                strip.position = arcPos(a, radius - 0.182, y + 0.012)
                strip.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
                root.addChild(strip)
            }
            // 书体加密贴合（弧距≈书宽），不再稀疏悬空；自然变化借
            // 程序化书架原理：偶有空缺、抽出半截、斜靠邻书，整排
            // 不再是克隆阵列（样本书邻域保持整齐聚焦）
            for i in 0..<33 {
                if i == 15 || i == 17 { continue } // 样本书两侧留白聚焦
                let a = (Float(i) - 16) * 0.036
                let seed = row * 33 + i
                let isSample = i == 16
                if !isSample && (i < 13 || i > 19) && seed % 17 == 8 { continue } // 偶有空缺
                let base = isSample ? UIColor(sampleBooks[row].color) : palette[seed % palette.count]
                let h = isSample ? Float(0.44) : 0.36 + Float((seed * 13) % 7) * 0.011
                let w = isSample ? Float(0.115) : 0.062 + Float((seed * 7) % 4) * 0.006
                let depth: Float = isSample ? 0.28 : 0.24 + Float((seed * 5) % 3) * 0.012
                var jitter = Float((seed * 11) % 5 - 2) * 0.004
                if !isSample && seed % 9 == 4 { jitter -= 0.038 } // 抽出半截
                let leaning = !isSample && (i < 13 || i > 19) && seed % 11 == 5
                let lean: Float = leaning ? (seed % 22 == 5 ? 0.07 : -0.07) : 0
                let pos = arcPos(a, radius + jitter, plankTop + h / 2 * cos(lean))
                if isSample {
                    let slot = Entity()
                    slot.position = pos
                    let spine = spineMaterial(row: row, sample: true, color: base, seed: seed)
                    slot.addChild(ShelfVolume.make(book: sampleBooks[row], size: [w, h, depth],
                                                   spine: spine, pages: pages))
                    root.addChild(slot)
                    continue
                }
                let book = ModelEntity(mesh: .generateBox(size: [w, h, depth], cornerRadius: 0.006),
                                       materials: [spineMaterial(row: row, sample: false, color: shaded(base, angle: a), seed: seed)])
                book.position = pos
                book.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
                    * simd_quatf(angle: lean, axis: [0, 0, 1])
                root.addChild(book)
                // 书脊题签：普通书每四本一枚米色签牌贴脊面，给整排
                // 书脊可读的节奏细节（斜靠书跳过，避免签牌悬空）
                if !leaning && seed % 4 == 1 {
                    let label = ModelEntity(mesh: .generateBox(size: [w * 0.62, 0.075, 0.004]),
                                            materials: [pbr(UIColor(red: 0.80, green: 0.72, blue: 0.55, alpha: 1),
                                                            roughness: 0.55, clearcoat: 0.1)])
                    label.position = arcPos(a, radius + jitter - depth / 2 - 0.002,
                                            plankTop + h * 0.72)
                    label.orientation = simd_quatf(angle: -a, axis: [0, 1, 0])
                    root.addChild(label)
                }
                // 接触阴影：书脚压在层板上
                let contact = ModelEntity(mesh: .generateBox(size: [w + 0.012, 0.006, depth + 0.02]), materials: [shadowMat])
                contact.position = arcPos(a, radius + jitter, plankTop + 0.003)
                contact.orientation = book.orientation
                root.addChild(contact)
                // 书顶页口：米色纸页与封面分开，厚度可读（斜靠书
                // 顶面已倾斜，跳过页口/凸带避免悬空错位）
                if !leaning {
                    let top = ModelEntity(mesh: .generateBox(size: [w * 0.80, 0.010, depth * 0.86]), materials: [pages])
                    top.position = arcPos(a, radius + jitter + 0.008, plankTop + h + 0.002)
                    top.orientation = book.orientation
                    root.addChild(top)
                }
                // 普通书每三本一道哑光带
                if !leaning && seed % 3 == 0 {
                    let band = ModelEntity(mesh: .generateBox(size: [w + 0.004, 0.016, depth + 0.004]),
                                           materials: [pbr(shaded(base, angle: a), roughness: 0.45, clearcoat: 0.2)])
                    band.position = arcPos(a, radius + jitter, plankTop + h * 0.82)
                    band.orientation = book.orientation
                    root.addChild(band)
                }
            }
        }
    }
}
