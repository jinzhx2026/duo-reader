import RealityKit
import SwiftUI

/// Move the slot, leaving the bound volume's local transform to the pickup gesture.
/// No duplicate copy of the destination remains in the archive while it is travelling.
@MainActor
final class HallTransition {
    private var motion: Task<Void, Never>?
    private var settle: (() -> Void)?
    private(set) var active = false

    @MainActor private struct Pose {
        let point: SIMD3<Float>
        let turn: simd_quatf
        let scale: SIMD3<Float>
        init(_ node: Entity, in root: Entity) {
            point = node.position(relativeTo: root)
            turn = node.orientation(relativeTo: root)
            scale = node.scale
        }
    }

    private struct Part {
        let node: Entity
        let pose: Pose
        let label: String
    }

    private func parts(_ root: Entity) -> [String: Part] {
        var result = [String: Part]()
        for row in root.children where row.name == "gallery" {
            for node in row.children {
                if node.name == "book-slot", let volume = node.children.first {
                    result[volume.name] = Part(node: node, pose: Pose(node, in: root), label: node.children.first(where: { $0.name.hasPrefix("edition-title|") })?.name ?? volume.name)
                } else if node.name.hasPrefix(StarJacket.prefix) {
                    result[node.name] = Part(node: node, pose: Pose(node, in: root), label: node.name)
                } else if node.name.hasPrefix("plate|") {
                    let key = node.name.components(separatedBy: "|").prefix(2).joined(separator: "|")
                    result[key] = Part(node: node, pose: Pose(node, in: root), label: node.name)
                }
            }
        }
        return result
    }

    func finish() {
        motion?.cancel()
        settle?()
        settle = nil
        active = false
    }

    func replace(in root: Entity, animated: Bool, build: () -> Void) {
        finish()
        let old = parts(root)
        let previous = root.children.filter { $0.name == "gallery" || $0.name.hasPrefix("racks-") }
        build()
        for row in previous { row.removeFromParent() }
        guard animated, !old.isEmpty else { return }
        let next = parts(root)
        var apply = [(Float) -> Void]()
        var cleanup = [() -> Void]()
        var crossesAisle = false
        // Stable angular order keeps neighbouring spines in one short wave.
        let arriving = next.filter { key, part in
            guard part.node.name == "book-slot" else { return false }
            guard let prior = old[key] else { return true }
            return prior.label != part.label || simd_distance(prior.pose.point, part.pose.point) >= 0.001
        }.sorted { lhs, rhs in
            let a = lhs.value.pose.point, b = rhs.value.pose.point
            let x = atan2(a.x, -a.z), y = atan2(b.x, -b.z)
            return x == y ? lhs.key < rhs.key : x < y
        }
        let ranks = Dictionary(uniqueKeysWithValues: arriving.enumerated().map { ($0.element.key, $0.offset) })
        let spread = min(Float(0.25), Float(max(0, arriving.count - 1)) * 0.075)
        if arriving.count > 1 { ArchiveAudit.record("rack-wave-" + String(arriving.count)) }
        for (key, item) in next {
            let origin = old[key]
            let to = item.pose
            let sign = key.hasPrefix("plate|")
            if let origin, origin.label == item.label, simd_distance(origin.pose.point, to.point) < 0.001 { continue }
            let node = item.node
            let local = node.transform
            cleanup.append { node.transform = local }
            if key.hasPrefix(StarJacket.prefix) {
                // Returning to an empty slot: close only after the book has cleared the rack.
                apply.append { t in StarJacket.open(node, fraction: 1 - Self.ease((t - 0.42) / 0.56)) }
                cleanup.append { StarJacket.open(node, fraction: 0) }
                ArchiveAudit.record("jacket-restore-" + key)
                continue
            }
            if sign {
                // Rotate the old name away before presenting its reverse.
                if let prior = origin {
                    let previousSign = prior.node
                    root.addChild(previousSign)
                    previousSign.position = prior.pose.point
                    cleanup.append { previousSign.removeFromParent() }
                    apply.append { t in
                        let f = Self.ease((t - 0.18) / 0.35)
                        previousSign.isEnabled = f < 1
                        previousSign.orientation = prior.pose.turn * simd_quatf(angle: -.pi/2 * f, axis: [1,0,0])
                    }
                }
                apply.append { t in
                    let f = Self.ease((t - 0.53) / 0.38)
                    node.isEnabled = f > 0
                    node.orientation = local.rotation * simd_quatf(angle: .pi/2 * (1-f), axis: [1,0,0])
                }
                cleanup.append { node.isEnabled = true }
                continue
            }
            let from = origin?.pose ?? to
            let fresh = origin == nil || origin?.label != item.label
            let a = atan2(from.point.x, -from.point.z)
            let b = atan2(to.point.x, -to.point.z)
            let arc = atan2(sin(b-a), cos(b-a))
            if origin != nil && abs(arc) > 0.7 { crossesAisle = true }
            let r0 = hypot(from.point.x, from.point.z)
            let r1 = hypot(to.point.x, to.point.z)
            let glow = Self.beacon(node, warm: false)
            let rank = ranks[key] ?? 0
            let delay = spread * Float(rank) / Float(max(1, arriving.count - 1))
            let lane = arriving.count > 1 ? Float(rank % 3) * 0.055 : 0
            cleanup.append { glow.removeFromParent() }
            apply.append { progress in
                let t = max(0, (progress - delay) / (1 - spread))
                let f = Self.ease((t - 0.12) / 0.80)
                let lift = sin(Float.pi * f)
                let angle = a + arc * f
                let radius = r0 + (r1-r0)*f - (fresh ? 0.54 * (1-f) : 0.48 * lift)
                let height = from.point.y + (to.point.y - from.point.y) * f + (0.22 + lane) * lift
                node.setPosition([radius*sin(angle), height, -radius*cos(angle)], relativeTo: root)
                let turn = simd_slerp(from.turn, to.turn, f)
                node.setOrientation(turn * simd_quatf(angle: (fresh ? 1.25 * (1-f) : 0.33 * lift), axis: [0,1,0]), relativeTo: root)
                node.scale = to.scale * (fresh ? 0.015 + 0.985 * Self.ease(t/0.58) : 1)
                glow.position.y = -0.19 + 0.38 * f
                glow.scale.x = max(0.01, lift)
            }
        }
        for (key, part) in old where next[key] == nil && !key.hasPrefix("plate|") {
            let slot = part.node
            root.addChild(slot)
            slot.position = part.pose.point
            slot.orientation = part.pose.turn
            if key.hasPrefix(StarJacket.prefix) {
                apply.append { t in StarJacket.open(slot, fraction: Self.ease(t / 0.49)) }
                cleanup.append { slot.removeFromParent() }
                ArchiveAudit.record("jacket-open-" + key)
                continue
            }
            let glow = Self.beacon(slot, warm: true)
            cleanup.append { slot.removeFromParent() }
            apply.append { t in
                let f = Self.ease((t - 0.10)/0.75)
                slot.position = part.pose.point + part.pose.turn.act([0, 0.16 * sin(.pi*f), 0.56*f])
                slot.orientation = part.pose.turn * simd_quatf(angle: -.pi/2 * f, axis: [0,1,0])
                slot.scale = part.pose.scale * (1 - 0.995 * Self.ease((f-0.36)/0.64))
                glow.position.y = 0.19 - 0.38 * f
            }
        }
        guard !apply.isEmpty else { return }
        active = true
        settle = { for action in cleanup { action() } }
        for action in apply { action(0) }
        // Track books while changing aisles. For a single destination, let the
        // camera turn towards the shelf before revealing the new spine or sign.
        let approach = crossesAisle ? 0 : 920
        motion = Task { @MainActor [weak self] in
            if approach > 0 {
                do { try await Task.sleep(for: .milliseconds(approach)) } catch { return }
            }
            guard !Task.isCancelled else { return }
            ArchiveAudit.record("rack-motion-start")
            let start = ProcessInfo.processInfo.systemUptime
            while !Task.isCancelled {
                let elapsed = ProcessInfo.processInfo.systemUptime - start
                let progress = min(Float(elapsed / 1.72) * (1 - spread), 1)
                for action in apply { action(progress) }
                if progress >= 1 { break }
                try? await Task.sleep(for: .milliseconds(16))
            }
            guard !Task.isCancelled else { return }
            self?.finish()
            ArchiveAudit.record("rack-motion-end")
        }
    }

    private static func ease(_ t: Float) -> Float {
        let x = min(max(t, 0), 1)
        return x*x*(3-2*x)
    }

    private static func beacon(_ parent: Entity, warm: Bool) -> ModelEntity {
        let band = ModelEntity(mesh: .generateBox(size: [0.114,0.006,0.004]),
                               materials: [UnlitMaterial(color: warm ? .orange : .cyan)])
        band.position.z = 0.161
        parent.addChild(band)
        return band
    }
}
