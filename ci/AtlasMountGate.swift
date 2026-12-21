import SwiftUI
import UIKit

// Disposable launch experiment only. The bridge observes the actual window
// that owns the shelf and removes itself after opening the one-shot gate.
struct AtlasMountGate: UIViewRepresentable {
    let active: Bool
    let expected: CGSize
    let open: () -> Void

    final class Sampler: UIView {
        struct Sample: Equatable {
            let window: ObjectIdentifier
            let viewport: CGRect
            let bounds: CGRect
            let insets: UIEdgeInsets
            let scale: CGFloat
        }
        var active = false
        var expected = CGSize.zero
        var open: (() -> Void)?
        var last: Sample?
        var link: CADisplayLink?
        var reason = ""

        override func didMoveToWindow() {
            super.didMoveToWindow()
            stop()
            guard window != nil else { return }
            let clock = CADisplayLink(target: self, selector: #selector(sample(_:)))
            clock.add(to: .main, forMode: .common)
            link = clock
        }

        func stop() {
            link?.invalidate()
            link = nil
            last = nil
        }

        private func reset(_ why: String) {
            last = nil
            if reason != why {
                reason = why
                AtlasLaunchTrace.log("mount-hold=\(why)")
            }
        }

        @objc private func sample(_ clock: CADisplayLink) {
            guard active, UIApplication.shared.applicationState == .active else {
                reset("inactive"); return
            }
            guard let window, window.windowScene?.activationState == .foregroundActive,
                  window.isKeyWindow, !window.isHidden, window.alpha > 0 else {
                reset("window"); return
            }
            let rect = convert(bounds, to: window)
            guard !rect.isEmpty, !rect.isInfinite, rect.intersects(window.bounds),
                  expected.width > 0, expected.height > 0,
                  abs(rect.width - expected.width) < 1, abs(rect.height - expected.height) < 1
            else { reset("layout"); return }
            let next = Sample(window: ObjectIdentifier(window), viewport: rect, bounds: window.bounds,
                              insets: window.safeAreaInsets, scale: window.traitCollection.displayScale)
            guard last == next else {
                last = next
                reason = "sampled"
                AtlasLaunchTrace.log("layout-sample tick=\(clock.timestamp) viewport=\(rect) expected=\(expected)")
                return
            }
            AtlasLaunchTrace.log("mount-ready tick=\(clock.timestamp) stable=2 active=true key=true viewport=\(rect)")
            stop()
            open?()
            open = nil
        }
    }

    func makeUIView(context: Context) -> Sampler {
        let v = Sampler()
        v.isUserInteractionEnabled = false
        v.isAccessibilityElement = false
        return v
    }

    func updateUIView(_ view: Sampler, context: Context) {
        if view.active != active || view.expected != expected { view.last = nil }
        view.active = active
        view.expected = expected
        view.open = open
    }

    static func dismantleUIView(_ view: Sampler, coordinator: ()) {
        view.stop()
        view.open = nil
    }
}
