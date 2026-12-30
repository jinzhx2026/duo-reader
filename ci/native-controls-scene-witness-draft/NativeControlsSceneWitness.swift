#if targetEnvironment(simulator) && NATIVE_CONTROLS_SCENE_WITNESS
import SwiftUI
import UIKit

// Dormant test diagnostic; never a layout driver, never an injected edge or scene.
struct NativeControlsSceneWitness: UIViewRepresentable {
    enum Role: String { case gallery = "GALLERY", reader = "READER" }
    let role: Role
    let edge: HorizontalEdge?
    let stacked: Bool

    func makeUIView(context: Context) -> WitnessView {
        let view = WitnessView()
        view.backgroundColor = .clear
        view.isUserInteractionEnabled = false
        view.isAccessibilityElement = true
        view.accessibilityTraits = .staticText
        view.accessibilityLabel = "Native controls scene observation"
        view.accessibilityIdentifier = "controls-native-scene-" + role.rawValue
        return view
    }

    func updateUIView(_ view: WitnessView, context: Context) {
        view.configure(role: role, edge: edge, stacked: stacked)
    }

    // All scene/window reads come from this mounted view, on UIKit's main actor.
    // An unattached update is not a receipt. A move invalidates prior observation.
    final class WitnessView: UIView {
        private struct Observation {
            let role: Role
            let edge: HorizontalEdge?
            let stacked: Bool
        }
        private weak var configuredWindow: UIWindow?
        private var observation: Observation?

        override func didMoveToWindow() {
            super.didMoveToWindow()
            configuredWindow = nil
            observation = nil
        }

        func configure(role: Role, edge: HorizontalEdge?, stacked: Bool) {
            guard let window else {
                configuredWindow = nil
                observation = nil
                return
            }
            configuredWindow = window
            observation = Observation(role: role, edge: edge, stacked: stacked)
        }

        private func finite(_ rect: CGRect) -> Bool {
            [rect.minX, rect.minY, rect.width, rect.height].allSatisfy(\.isFinite) &&
                rect.width > 0 && rect.height > 0
        }

        private func sameBounds(_ lhs: CGRect, _ rhs: CGRect) -> Bool {
            finite(lhs) && finite(rhs) &&
                abs(lhs.minX-rhs.minX) <= 1 && abs(lhs.minY-rhs.minY) <= 1 &&
                abs(lhs.width-rhs.width) <= 1 && abs(lhs.height-rhs.height) <= 1
        }

        override var accessibilityValue: String? {
            get {
                guard let window, configuredWindow === window, let observed = observation,
                      let scene = window.windowScene else { return "CONTROLS_SCENE_V1 HOLD_MOUNT" }
                let scenes = UIApplication.shared.connectedScenes
                guard scenes.count == 1, let sole = scenes.first as? UIWindowScene,
                      sole === scene else { return "CONTROLS_SCENE_V1 HOLD_SCENES" }
                guard scene.activationState == .foregroundActive,
                      window.isKeyWindow, !window.isHidden, window.alpha > 0 else {
                    return "CONTROLS_SCENE_V1 HOLD_ACTIVE"
                }
                let screen = scene.screen.coordinateSpace
                let mappedWindow = window.convert(window.bounds, to: screen)
                let mappedScene = scene.coordinateSpace.convert(scene.coordinateSpace.bounds, to: screen)
                guard sameBounds(mappedWindow, screen.bounds), sameBounds(mappedScene, screen.bounds) else {
                    return "CONTROLS_SCENE_V1 HOLD_COVERAGE"
                }
                let edge: String
                switch observed.edge {
                case .none: edge = "NONE"
                case .some(.leading): edge = "LEADING"
                case .some(.trailing): edge = "TRAILING"
                @unknown default: return "CONTROLS_SCENE_V1 HOLD_EDGE"
                }
                // Preferred edge is not proof that a vertical bar is visible.
                // No raw window, screen, scene, host, process, user, or identifier logs.
                return "CONTROLS_SCENE_V1 OBSERVED \(observed.role.rawValue) EDGE_\(edge) STACKED_\(observed.stacked ? "YES" : "NO") ONE_CONNECTED_ACTIVE_COVERAGE"
            }
            set { /* computed actual observation, never accept injected value */ }
        }
    }
}
#endif
