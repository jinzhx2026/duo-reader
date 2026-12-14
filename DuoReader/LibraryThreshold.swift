import SwiftUI

/// The Home Screen icon belongs to AppIcon. This scene uses separate artwork
/// and real-time foreground motes, without loading the 3D library offscreen.
struct LibraryThreshold: View {
    let enter: () -> Void
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    private let gold = Color(red: 1, green: 0.83, blue: 0.55)
    private let night = Color(red: 0.006, green: 0.022, blue: 0.055)

    var body: some View {
        GeometryReader { geo in
            let w = geo.size.width
            let h = geo.size.height
            let wide = w > h
            let artworkWidth = wide ? w * 0.5 : w
            let plate = min(artworkWidth, h * 0.76)
            Button(action: enter) {
                ZStack {
                    night
                    sky(width: plate)
                        .position(x: wide ? w * 0.27 : w * 0.5, y: h * (wide ? 0.59 : 0.49))
                    wordmark(short: h < 490)
                        .frame(width: wide ? w * 0.42 : w * 0.9)
                        .position(x: wide ? w * 0.75 : w * 0.5, y: h * (wide ? 0.5 : 0.777))
                }
                .frame(width: w, height: h)
                .clipped()
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityLabel("知树阅读，轻触开启图书馆")
            .accessibilityIdentifier("enter-library")
        }
        .ignoresSafeArea()
    }

    private func sky(width: CGFloat) -> some View {
        ZStack {
            Image("OrbitalBook").resizable().scaledToFit()
            if !reduceMotion {
                TimelineView(.animation(minimumInterval: 1.0 / 30)) { tick in
                    sparks(time: tick.date.timeIntervalSinceReferenceDate)
                }
                .allowsHitTesting(false)
            }
        }
        .frame(width: width, height: width * 1.5)
        .mask {
            LinearGradient(colors: [.clear, .white, .white, .white, .white, .white, .white, .clear],
                           startPoint: .top, endPoint: .bottom)
        }
        .mask {
            LinearGradient(stops: [
                .init(color: .clear, location: 0), .init(color: .white, location: 0.09),
                .init(color: .white, location: 0.91), .init(color: .clear, location: 1)
            ], startPoint: .leading, endPoint: .trailing)
        }
    }

    // Staggered gold sparks rise from the binding on individual arcs.
    private func sparks(time: Double) -> some View {
        Canvas { context, size in
            for i in 0..<26 {
                let seed = Double(i)
                let t = (time / (4.4 + 0.7 * sin(seed)) + seed * 0.618).truncatingRemainder(dividingBy: 1)
                let drift = sin(seed * 7.9 + t * 1.7) * 0.21 * t
                let x = size.width * CGFloat(0.5 + drift)
                let y = size.height * CGFloat(0.445 - t * 0.29)
                let glow = gold.opacity(sin(t * .pi) * 0.87)
                let r = CGFloat(1.25 + 0.6 * cos(seed * 4))
                let center = CGPoint(x: x, y: y)
                let halo = CGRect(x: x - 3*r, y: y - 3*r, width: 6*r, height: 6*r)
                context.fill(Path(ellipseIn: halo),
                             with: .radialGradient(Gradient(colors: [glow, .clear]),
                                                   center: center, startRadius: 0, endRadius: 3*r))
                context.fill(Path(ellipseIn: CGRect(x: x-r/2, y: y-r/2, width: r, height: r)),
                             with: .color(glow))
            }
        }
        .blendMode(.plusLighter)
    }

    private func wordmark(short: Bool) -> some View {
        VStack(spacing: short ? 10 : 15) {
            Text("知树阅读")
                .font(.custom("Songti SC", fixedSize: short ? 32 : 42))
                .tracking(short ? 6 : 10)
                .foregroundStyle(Color(red: 1, green: 0.95, blue: 0.84))
                .lineLimit(1).minimumScaleFactor(0.72)
                .shadow(color: .black, radius: 8)
            HStack(spacing: 12) {
                Rectangle().frame(width: 28, height: 0.6)
                Text("DUO READER").font(.system(size: 10, weight: .medium)).tracking(4)
                Rectangle().frame(width: 28, height: 0.6)
            }
            .foregroundStyle(gold)
            Text("轻触开启")
                .font(.system(size: 15, weight: .medium)).tracking(4)
                .foregroundStyle(Color(red: 0.8, green: 0.94, blue: 1))
                .frame(width: 154, height: 46)
                .background(.cyan.opacity(0.07), in: Capsule())
                .overlay(Capsule().stroke(.cyan.opacity(0.45), lineWidth: 0.7))
                .padding(.top, short ? 10 : 22)
        }
    }
}
