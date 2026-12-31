import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

// Keep all stock single-page, pull, parallax, landing, UV and length checks.
testCurl()

private func checkTip(stacked: Bool, spine: CGFloat, backward: Bool, row: Int) {
    let span: CGFloat = 951
    let size = stacked ? CGSize(width: 669, height: span) : CGSize(width: span, height: 669)
    let division = stacked
        ? CGRect(x: 0, y: spine - 22, width: size.width, height: 44)
        : CGRect(x: spine - 22, y: 0, width: 44, height: size.height)
    let layout = ReaderLayout(size: size, division: division, active: true, posture: .partial)
    precondition(layout.spread && layout.stacked == stacked && layout.spine == spine)
    let axis = stacked ? 1 : 0
    let root = row * (CurlMesh.columns + 1)
    let grip = CGFloat(row) / CGFloat(CurlMesh.rows)
    let crossing = backward ? spine / span : 1 - spine / span
    let fractions: [CGFloat] = [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1, crossing]
    for fraction in fractions {
        let distance = span * fraction * (backward ? 1 : -1)
        let translation = stacked ? CGSize(width: 0, height: distance) : CGSize(width: distance, height: 0)
        let amount = layout.dragProgress(translation)
        let mesh = CurlMesh(progress: backward ? 1 + amount : amount,
                            grab: grip, layout: layout, backward: backward)
        let bound = CGFloat(mesh.vertices[root].position[axis]) * span
        let tip = CGFloat(mesh.vertices[root + CurlMesh.columns].position[axis]) * span
        let expected = backward ? distance : span + distance
        precondition(abs(bound - spine) < 0.001)
        precondition(abs(tip - expected) < 0.25,
                     "spine=\(spine) stacked=\(stacked) back=\(backward) tip=\(tip) expected=\(expected)")
    }
}

for stacked in [false, true] {
    for spine: CGFloat in [380, 470, 475.5, 481, 571] {
        for backward in [false, true] {
            for row in [0, CurlMesh.rows / 2, CurlMesh.rows] {
                checkTip(stacked: stacked, spine: spine, backward: backward, row: row)
            }
        }
    }
}
print("CurlMesh held tips: 480 spread poses including measured spine crossings passed")

// A 1/40-span sweep skips the first and last partial mesh cell entirely.
// Measure actual displacements on both sides of the spine as well as at rest.
private func checkMicroTravel(_ stacked: Bool, _ spine: CGFloat, _ backward: Bool, _ row: Int) -> Int {
    let span: CGFloat = 951
    let size = stacked ? CGSize(width: 669, height: span) : CGSize(width: span, height: 669)
    let division = stacked
        ? CGRect(x: 0, y: spine - 22, width: size.width, height: 44)
        : CGRect(x: spine - 22, y: 0, width: 44, height: size.height)
    let layout = ReaderLayout(size: size, division: division, active: true, posture: .partial)
    let axis = stacked ? 1 : 0
    let grip = CGFloat(row) / CGFloat(CurlMesh.rows)
    let crossing = backward ? spine : span - spine
    let edge: [CGFloat] = [0, 0.125, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 2.8, 3, 4, 6, 8]
    let across: [CGFloat] = [-2, -1, 0, 1, 2, 3]
    let travel = edge + across.map { crossing + $0 } + edge.reversed().map { span - $0 }
    var lastDistance: CGFloat = 0
    var lastPosition: CGFloat = 0
    for distance in travel {
        let signed = backward ? distance : -distance
        let drag = stacked ? CGSize(width: 0, height: signed) : CGSize(width: signed, height: 0)
        let amount = layout.dragProgress(drag)
        let mesh = CurlMesh(progress: backward ? 1 + amount : amount,
                            grab: grip, layout: layout, backward: backward)
        let stride = CurlMesh.columns + 1
        let i = row * stride + CurlMesh.columns
        let tip = mesh.vertices[i].position
        let position = backward ? CGFloat(tip[axis]) * span : (1 - CGFloat(tip[axis])) * span
        precondition(abs(position - distance) < 0.25, "edge displacement mismatch at \(distance)")
        if distance > 0 {
            precondition(position > lastPosition, "tip stalled or reversed")
            if abs(distance - crossing) <= 1 {
                let rate = (position - lastPosition) / (distance - lastDistance)
                precondition(abs(rate - 1) < 0.01, "tip rate changed across spine")
            }
        }
        lastDistance = distance
        lastPosition = position
        for r in max(0, row - 1)...min(CurlMesh.rows, row + 1) {
            let end = r * stride + CurlMesh.columns
            let point = mesh.vertices[end].position
            if r > 0 { precondition(point[1 - axis] > mesh.vertices[end - stride].position[1 - axis]) }
            precondition(point.z.isFinite && point.z >= 0)
            if distance == 0 || distance == span { precondition(point.z < 0.00001) }
        }
    }
    return travel.count
}

var microCount = 0
for stacked in [false, true] {
    for spine: CGFloat in [230, 380, 475.5, 571, 720] {
        for backward in [false, true] {
            for row in [0, CurlMesh.rows / 2, CurlMesh.rows] {
                microCount += checkMicroTravel(stacked, spine, backward, row)
            }
        }
    }
}
precondition(microCount == 2160)
print("CurlMesh edge tracking: 2160 endpoint and crossing samples passed")

// A single forward curl travels twice the phase displacement; a pull travels
// once. Sample at the projected contact, including grips between mesh rows.
private func checkSingle(_ layout: ReaderLayout, _ grip: CGFloat, _ backward: Bool) -> Int {
    precondition(!layout.spread && !layout.stacked)
    let width = layout.extent
    let edge: [CGFloat] = [0, 0.01, 0.025, 0.05, 0.1, 0.125, 0.25, 0.375, 0.5, 0.625,
                           0.75, 0.875, 1, 1.25, 1.5, 1.75, 2, 2.25, 2.5, 2.73, 2.8, 3, 4, 6, 8]
    let middle: [CGFloat] = [0.125, 0.25, 0.5, 0.75, 0.875]
    let steps = edge + middle.map { width * $0 } + edge.reversed().map { width - $0 }
    let lower = min(CurlMesh.rows - 1, Int(grip * CGFloat(CurlMesh.rows)))
    let stride = CurlMesh.columns + 1
    let i = lower * stride + CurlMesh.columns
    var prior: CGFloat = -1
    for distance in steps {
        let drag = CGSize(width: backward ? distance : -distance, height: 0)
        let amount = layout.dragProgress(drag)
        let mesh = CurlMesh(progress: backward ? 1 + amount : amount,
                            grab: grip, layout: layout, backward: backward)
        let a = mesh.vertices[i].position
        let b = mesh.vertices[i + stride].position
        precondition(b.y > a.y)
        let weight = (Float(grip) - a.y) / (b.y - a.y)
        precondition(weight >= -0.00001 && weight <= 1.00001)
        let contact = CGFloat(a.x + weight * (b.x - a.x))
        let moved = width * (backward ? contact : 1 - contact)
        precondition(moved > prior, "single-page tip stalled or reversed")
        precondition(abs(moved - distance) < 0.25,
                     "width=\(width) back=\(backward) grip=\(grip) d=\(distance) actual=\(moved)")
        prior = moved
        for row in lower...(lower + 1) {
            for col in 1...CurlMesh.columns {
                let index = row * stride + col
                let point = mesh.vertices[index].position
                let delta = point - mesh.vertices[index - 1].position
                precondition(abs(hypot(delta.x, delta.z) - 1 / Float(CurlMesh.columns)) < 0.00001)
                precondition(point.z >= 0 && point.z.isFinite)
            }
        }
    }
    return steps.count
}

var singleCount = 0
let comparison = ReaderLayout(size: CGSize(width: 951, height: 669)).pages(for: .atlas)
precondition(comparison.extent == 475.5)
let phones = [CGFloat(375), 402, 466].map { ReaderLayout(size: CGSize(width: $0, height: 678)) }
for layout in phones + [comparison] {
    for backward in [false, true] {
        for grip: CGFloat in [0, 1.0 / 96, 0.5, 95.0 / 96, 1] {
            singleCount += checkSingle(layout, grip, backward)
        }
    }
}
precondition(singleCount == 2200)
print("CurlMesh single-page tracking: 2200 forward and pull samples passed")
