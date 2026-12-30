#if targetEnvironment(simulator) && NATIVE_READER_HOST_WITNESS
import SwiftUI
import UIKit

extension EnvironmentValues {
    @Entry var nativeReaderHostWitnessEnabled: Bool = false
}

// Test-only, read-only observer of actual public UIKit containment and the
// same SwiftUI insets supplied to the reader. Never a layout driver.
@MainActor struct NativeReaderHostWitness: UIViewRepresentable {
    let contentInsets: EdgeInsets

    func makeUIView(context: Context) -> WitnessView {
        let view = WitnessView()
        view.backgroundColor = .clear
        view.isUserInteractionEnabled = false
        view.isAccessibilityElement = true
        view.accessibilityTraits = .staticText
        view.accessibilityLabel = "Reader host observation"
        view.accessibilityIdentifier = "native-reader-host-witness"
        return view
    }

    func updateUIView(_ view: WitnessView, context: Context) {
        view.configure(contentInsets)
    }

    @MainActor final class WitnessView: UIView {
        // Single fresh test process, first qualified mount only; never reset
        // or serialize identities. A detached/replaced bound owner latches.
        private static var bound = false
        private static var invalidated = false
        private static weak var boundWitness: WitnessView?
        private static weak var boundNav: UINavigationController?
        private static weak var boundWindow: UIWindow?

        private weak var configuredWindow: UIWindow?
        private var observedInsets: EdgeInsets?

        override func didMoveToWindow() {
            super.didMoveToWindow()
            if Self.bound, Self.boundWitness === self, Self.boundWindow !== window {
                Self.invalidated = true
            }
            configuredWindow = nil
            observedInsets = nil
        }

        func configure(_ insets: EdgeInsets) {
            guard let window else {
                configuredWindow = nil
                observedInsets = nil
                return
            }
            configuredWindow = window
            observedInsets = insets
        }

        private func finite(_ rect: CGRect) -> Bool {
            [rect.minX, rect.minY, rect.maxX, rect.maxY, rect.width, rect.height].allSatisfy(\.isFinite) &&
                rect.width > 0 && rect.height > 0
        }

        private func sameBounds(_ a: CGRect, _ b: CGRect) -> Bool {
            finite(a) && finite(b) && abs(a.minX-b.minX) <= 1 && abs(a.minY-b.minY) <= 1 &&
                abs(a.width-b.width) <= 1 && abs(a.height-b.height) <= 1
        }

        private func vector(_ values: [CGFloat]) -> String? {
            // Bounded quarter-point observation; transient AX only, never
            // printed. These four distinct spaces must not be conflated.
            guard values.count == 4, values.allSatisfy({ $0.isFinite && $0 >= 0 && $0 <= 4096 }) else { return nil }
            return values.map { String(Int(($0 * 4).rounded())) }.joined(separator: ",")
        }

        private func vector(_ insets: UIEdgeInsets) -> String? {
            vector([insets.top, insets.left, insets.bottom, insets.right])
        }

        private func containingNav() -> UINavigationController? {
            var cursor: UIResponder? = self
            var visited = Set<ObjectIdentifier>()
            for _ in 0..<32 {
                guard let current = cursor, visited.insert(ObjectIdentifier(current)).inserted else { return nil }
                if let controller = current as? UIViewController {
                    // First actual public responder controller only. Do not
                    // search arbitrary siblings or force load views.
                    return (controller as? UINavigationController) ?? controller.navigationController
                }
                cursor = current.next
            }
            return nil
        }

        // Object observation only. Even a visible public UIKit object rect
        // never proves presence of Duo's unified physical vertical bar.
        private func barState(_ bar: UIView?, configuredHidden: Bool, window: UIWindow) -> String? {
            guard let bar, let barWindow = bar.window else {
                return configuredHidden ? "CONFIG_HIDDEN_DETACHED" : nil
            }
            guard barWindow === window else { return nil }
            let originalRect = bar.convert(bar.bounds, to: window)
            guard finite(window.bounds) else { return nil }
            guard [originalRect.minX, originalRect.minY, originalRect.maxX, originalRect.maxY,
                   originalRect.width, originalRect.height].allSatisfy(\.isFinite) else { return nil }
            if originalRect.isEmpty {
                return configuredHidden ? "CONFIG_HIDDEN_OBJECT_EMPTY" : nil
            }
            var rect = originalRect.intersection(window.bounds)
            var visible = true
            var cursor: UIView? = bar
            var visited = Set<ObjectIdentifier>()
            var reachedWindow = false
            for _ in 0..<32 {
                guard let current = cursor, visited.insert(ObjectIdentifier(current)).inserted,
                      current.alpha.isFinite else { return nil }
                if current.isHidden || current.alpha <= 0 { visible = false }
                if current.clipsToBounds {
                    let bounds = current.convert(current.bounds, to: window)
                    guard finite(bounds) else { return nil }
                    rect = rect.intersection(bounds)
                }
                if current === window { reachedWindow = true; break }
                cursor = current.superview
            }
            guard reachedWindow else { return nil }
            let plausible = visible && finite(rect)
            if configuredHidden {
                return plausible ? nil : "CONFIG_HIDDEN_OBJECT_NOT_SHOWN"
            }
            return plausible ? "CONFIG_VISIBLE_OBJECT_RECT" : nil
        }

        override var accessibilityValue: String? {
            get {
                guard !Self.invalidated else { return "READER_HOST_V1 HOLD_REPLACED" }
                guard let window, configuredWindow === window, let insets = observedInsets,
                      let scene = window.windowScene else { return "READER_HOST_V1 HOLD_MOUNT" }
                let scenes = UIApplication.shared.connectedScenes
                guard scenes.count == 1, let sole = scenes.first as? UIWindowScene, sole === scene,
                      scene.activationState == .foregroundActive, window.isKeyWindow,
                      !window.isHidden, window.alpha > 0 else { return "READER_HOST_V1 HOLD_SCENE" }
                let screen = scene.screen.coordinateSpace
                guard sameBounds(window.convert(window.bounds, to: screen), screen.bounds),
                      sameBounds(scene.coordinateSpace.convert(scene.coordinateSpace.bounds, to: screen), screen.bounds) else {
                    return "READER_HOST_V1 HOLD_COVERAGE"
                }
                guard let nav = containingNav(), let navView = nav.viewIfLoaded,
                      let top = nav.topViewController, let topView = top.viewIfLoaded,
                      nav.viewControllers.count == 1, navView.window === window, topView.window === window,
                      isDescendant(of: topView), nav.presentedViewController == nil,
                      top.presentedViewController == nil, nav.transitionCoordinator == nil,
                      top.transitionCoordinator == nil else { return "READER_HOST_V1 HOLD_CONTAINER" }
                if Self.bound {
                    guard Self.boundWitness === self, Self.boundNav === nav, Self.boundWindow === window else {
                        Self.invalidated = true
                        return "READER_HOST_V1 HOLD_REPLACED"
                    }
                }
                guard let navBar = barState(nav.navigationBar, configuredHidden: nav.isNavigationBarHidden, window: window),
                      let toolbar = barState(nav.toolbar, configuredHidden: nav.isToolbarHidden, window: window) else {
                    return "READER_HOST_V1 HOLD_BAR_OBJECT"
                }
                guard let swift = vector([insets.top, insets.leading, insets.bottom, insets.trailing]),
                      let container = vector(navView.safeAreaInsets),
                      let topInsets = vector(topView.safeAreaInsets),
                      let windowInsets = vector(window.safeAreaInsets) else { return "READER_HOST_V1 HOLD_INSETS" }
                Self.bound = true
                Self.boundWitness = self
                Self.boundNav = nav
                Self.boundWindow = window
                // FIRST-or-SAME is deliberately not transient: once bound, any
                // replacement is a permanent HOLD during this test process.
                // No object identifier, scene ID, path, pose or book data.
                return "READER_HOST_V1 BOUND NAV_\(navBar) TOOL_\(toolbar) SW_TLGBTR=\(swift) NAV_TLBR=\(container) TOP_TLBR=\(topInsets) WIN_TLBR=\(windowInsets)"
            }
            set { /* computed observation only */ }
        }
    }
}
#endif
