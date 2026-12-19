import SwiftUI

/// A single scene survives the hand-off to the 3D hall. No idle frame loop.
struct LibraryThreshold: View {
    let started: Bool
    let ready: Bool
    let prewarm: () -> Void
    let enter: () -> Void
    let finish: () -> Void
    @Environment(\.accessibilityReduceMotion) private var reduced
    @State private var growth = 0.0
    @State private var fading = false
    // Shader compilation on cold launch can take longer than the entire
    // reveal. Advance by at most one branch subdivision per display tick.
    private var progress: Double { reduced || started ? 1 : growth }
    var body: some View {
        GeometryReader { geo in
            let side = min(geo.size.width * 0.88, geo.size.height * 0.63, 470)
            let iconSide = 240 + (side - 240) * progress
            Button(action: enter) {
                ZStack {
                    if !reduced {
                        Image("BookCanopy").resizable().scaledToFit().frame(width: iconSide, height: iconSide)
                            .offset(y: -32 * progress)
                            .opacity(1 - min(1, progress * 3))
                    }
                    Canopy(progress: progress)
                        .frame(width: iconSide, height: iconSide)
                        .opacity(reduced ? 1 : min(1, progress * 3))
                        .offset(y: reduced ? -32 : -32 * progress)
                    VStack(spacing: 9) {
                    Text("知树阅读").font(.system(size: 26, weight: .medium, design: .serif)).tracking(7)
                    Text(started ? "正在连接藏书" : "轻触开启图书馆")
                        .font(.footnote).tracking(3).foregroundStyle(.cyan.opacity(0.85))
                    }
                    .opacity(progress)
                    .offset(y: side * 0.50 + 10)
                }
                .foregroundStyle(.white)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(RadialGradient(colors: [Color(red: 0.009 + 0.026 * progress, green: 0.025 + 0.13 * progress, blue: 0.06 + 0.15 * progress),
                                                     Color(red: 0.009, green: 0.025, blue: 0.06)],
                                           center: .center, startRadius: 0, endRadius: side * 0.82))
                .contentShape(Rectangle())
            }
            .opacity(fading ? 0 : 1)
            .buttonStyle(ThresholdPress()).allowsHitTesting(!started)
            .accessibilityIdentifier("enter-library")
            .task(id: reduced || started) {
                guard !started else { return }
                // End the finite reveal before mounting RealityKit. A cold
                // frame can cost seconds, so bound how much of the tree it skips.
                var last = ProcessInfo.processInfo.systemUptime
                while !reduced && growth < 1 {
                    do { try await Task.sleep(for: .milliseconds(16)) } catch { return }
                    let now = ProcessInfo.processInfo.systemUptime
                    let next = min(1, growth + min(0.05, now - last) / 1.15)
                    last = now
                    if growth < 0.5 && next >= 0.5 { ArchiveAudit.record("canopy-midpoint") }
                    growth = next
                }
                ArchiveAudit.record("canopy-complete")
                do { try await Task.sleep(for: .milliseconds(120)) } catch { return }
                if !Task.isCancelled { prewarm() }
            }
            .task(id: started && ready) {
                guard started && ready else { return }
                ArchiveAudit.record("threshold-ready")
                if !reduced {
                    withAnimation(.easeOut(duration: 0.22)) { fading = true }
                    do { try await Task.sleep(for: .milliseconds(250)) } catch { return }
                }
                if !Task.isCancelled { finish() }
            }
        }.ignoresSafeArea()
    }
}

// The button owns the entire screen. A system dim on press would expose
// the half-built RealityKit scene and then cover it again on release.
private struct ThresholdPress: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View { configuration.label }
}

private struct Canopy: View, Animatable {
    var progress: Double
    var animatableData: Double {
        get { progress }
        set { progress = newValue }
    }
    // Build the branching geometry only once, in an icon-sized coordinate space.
    private static let branches: [(Path, CGPoint, Int)] = {
        var lines: [(Path, CGPoint, Int)] = []
        func grow(_ p: CGPoint, _ a: Double, _ length: Double, _ depth: Int) {
            let q = CGPoint(x: p.x + cos(a) * length, y: p.y + sin(a) * length)
            var line = Path()
            line.move(to: p)
            line.addQuadCurve(to: q, control: CGPoint(x: p.x + (q.x-p.x)*0.32, y: (q.y+p.y)*0.5))
            lines.append((line,q,depth))
            if depth < 5 {
                grow(q,a-0.53,length*0.78,depth+1)
                grow(q,a+0.53,length*0.78,depth+1)
            }
        }
        grow(CGPoint(x: 160,y: 235), -.pi/2, 62, 0)
        return lines
    }()
    var body: some View {
        Canvas { ctx,size in
            ctx.scaleBy(x: size.width/320, y: size.height/320)
            let gold = Color(red: 1,green: 0.83,blue: 0.5)
            for i in 0..<3 {
                let d = CGFloat(i)*13
                let orbit = Path(ellipseIn: CGRect(x: 20+d,y: 14+d,width: 280-2*d,height: 280-2*d))
                ctx.stroke(orbit, with: .color(.cyan.opacity(0.19)), style: StrokeStyle(lineWidth: 0.7,dash: [1,5,12,4],dashPhase: progress*56))
            }
            var trunk = Path()
            trunk.move(to: CGPoint(x: 160, y: 264))
            trunk.addLine(to: CGPoint(x: 160, y: 234))
            ctx.stroke(trunk, with: .color(gold), lineWidth: 3.6)
            for sign in [-1.0, 1.0] {
                var root = Path()
                root.move(to: CGPoint(x: 160, y: 225))
                root.addQuadCurve(to: CGPoint(x: 160 + sign*46, y: 235),
                                  control: CGPoint(x: 160 + sign*6, y: 257))
                ctx.stroke(root, with: .color(gold.opacity(0.76)), lineWidth: 1.25)
            }
            for (line,q,depth) in Self.branches {
                let t = min(1,max(0,progress*7-Double(depth)))
                let ink = depth < 2 ? gold : Color.cyan
                ctx.stroke(line,with: .color(ink.opacity(0.22)),lineWidth: 0.9)
                ctx.stroke(line.trimmedPath(from: 0,to: t),with: .color(ink),lineWidth: 3.6-Double(depth)*0.53)
                let pulse = sin(t * .pi)
                if pulse > 0.02 {
                    let tail = line.trimmedPath(from: max(0, t - 0.22), to: t)
                    ctx.stroke(tail, with: .color(.white.opacity(pulse)), lineWidth: 2.4)
                }
                let r = 1.2 + t*1.2 + 3*pulse
                let star = CGRect(x: q.x-r,y: q.y-r,width: 2*r,height: 2*r)
                ctx.fill(Path(ellipseIn: star.insetBy(dx: -3,dy: -3)),with: .color(ink.opacity(0.12*t)))
                ctx.fill(Path(ellipseIn: star),with: .color(.white.opacity(0.35+t*0.65)))
            }
            for sign in [-1.0,1.0] {
                for layer in 0..<4 {
                    let d = Double(layer)*7
                    var leaf = Path()
                    leaf.move(to: CGPoint(x: 160,y: 260))
                    leaf.addQuadCurve(to: CGPoint(x: 160+sign*(99-d),y: 251-d*1.9),
                                      control: CGPoint(x: 160+sign*40,y: 243-d))
                    leaf.addLine(to: CGPoint(x: 160+sign*(97-d),y: 257-d*1.9))
                    leaf.addQuadCurve(to: CGPoint(x: 160,y: 266),control: CGPoint(x: 160+sign*44,y: 249-d))
                    ctx.fill(leaf,with: .color(gold.opacity(0.5+Double(layer)*0.16)))
                }
            }
        }
    }
}
