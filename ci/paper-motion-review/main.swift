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
