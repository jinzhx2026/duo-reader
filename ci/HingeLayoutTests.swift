import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

func testHingeLayout() {
    let curve = (0...180).map { ReaderHinge(.partial, degrees: Double($0)).relief(reduced: false) }
    precondition(curve[0] == 1 && curve[90] == 0.5 && curve[180] == 0)
    for (a, b) in zip(curve, curve.dropFirst()) {
        precondition(a >= b && a - b < 0.009)
    }
    for state in [ReaderHinge.unavailable, ReaderHinge(.unknown, degrees: 45),
                  ReaderHinge(.closed, degrees: 0), ReaderHinge(.open, degrees: 180),
                  ReaderHinge(.partial, degrees: .nan), ReaderHinge(.partial, degrees: nil)] {
        precondition(state.relief(reduced: false) == 0)
    }
    precondition(ReaderHinge(.partial, degrees: 30).relief(reduced: true) == 0)
    print("Binding relief: 181 angles, static fallbacks and reduced motion passed")
    let headings = LampText.headings(["第一章 归来", "第三章的故事还没写完。", "CHAPTER IV", "Chapter 12: Night"])
    precondition(headings == [0: "第一章 归来", 2: "CHAPTER IV", 3: "Chapter 12: Night"])
    let lamp = LampText("灯塔\n\n他说：“看那束光！”海面亮了。\n\n🌊又暗下来")
    precondition(lamp.title == "灯塔" && lamp.lines == ["他说：“看那束光！”", "海面亮了。", "🌊又暗下来"])
    precondition(LampText("  \n").lines.isEmpty)
    precondition(LampText("独句").lines == ["独句"])
    print("Lamp: quoted Chinese, paragraphs, emoji and empty text passed")
    for count in [0, 1, 2, 12, 201] {
        for i in 0..<max(1, count) {
            let window = ReadingWindow(count: count, spread: false, anchor: i)
            let d = window.foldedDepth()
            let joint = WrappedSection(width: 198, depth: d, progress: 1, limit: 26)
            if i == 0 { precondition(d == 0 && joint.radius < 1.61 && joint.lines == 0) }
            if count > 1 && i == count - 1 { precondition(d == 1 && joint.lines > 0) }
            if i > 0 {
                let prev = ReadingWindow(count: count, spread: false, anchor: i - 1)
                precondition(prev.foldedDepth(turn: 0.5) == window.foldedDepth(turn: -0.5))
            }
        }
    }
    for status in [ReaderHinge.Status.open, .partial] {
        let split = ReaderLayout(size: CGSize(width: 466, height: 669),
                                 division: CGRect(x: 225, y: 0, width: 16, height: 669),
                                 active: true, posture: status, compactPane: true)
        precondition(!split.spread && !split.stacked && split.fold == nil)
        for left in [true, false] {
            let leading: CGFloat = left ? 84 : 0
            let trailing: CGFloat = left ? 0 : 84
            let back: CGFloat = leading + 110
            let next: CGFloat = 466 - trailing - 110
            precondition(split.acceptsTurn(start: back, forward: false, before: leading, after: trailing))
            precondition(split.acceptsTurn(start: next, forward: true, before: leading, after: trailing))
            for forward in [false, true] {
                precondition(!split.acceptsTurn(start: leading + 191, forward: forward,
                                                before: leading, after: trailing))
            }
            let last = split.extent - trailing
            for resuming in [false, true] {
                for forward in [false, true] {
                    func allowed(_ x: CGFloat) -> Bool {
                        split.acceptsTurn(start: x, forward: forward, before: leading,
                                          after: trailing, resuming: resuming)
                    }
                    precondition(!allowed(leading - 0.5) && !allowed(last + 0.5))
                    precondition(allowed(leading) == (!forward || resuming))
                    precondition(allowed(last) == (forward || resuming))
                    precondition(allowed(leading + 191) == resuming)
                    // The same point moves under the toolbar when the pane swaps sides.
                    precondition(allowed(42) == (!left && (!forward || resuming)))
                    precondition(allowed(424) == (left && (forward || resuming)))
                }
                precondition(!split.acceptsTurn(start: 233, forward: true, before: 233,
                                                after: 233, resuming: resuming))
            }
            precondition(split.shelfWidth(leading: leading, trailing: trailing) == 382)
        }
    }
    var lastRadius: CGFloat = 0
    for i in 0...100 {
        let d = CGFloat(i) / 100
        let joint = WrappedSection(width: 198, depth: d, progress: 1, limit: 26)
        precondition(joint.radius > lastRadius && joint.radius <= 26)
        lastRadius = joint.radius
        precondition(joint.point(0).x == 0 && joint.point(0).z == 0)
        precondition(abs(joint.point(.pi).x) < 0.001)
        precondition(abs(joint.point(.pi).z - joint.radius * 2) < 0.001)
        precondition(WrappedSection(width: 198, depth: d, progress: 0, limit: 26).radius == 0)
    }
    for size in [CGSize(width: 320, height: 568), CGSize(width: 375, height: 667),
                 CGSize(width: 393, height: 852), CGSize(width: 430, height: 932),
                 CGSize(width: 466, height: 678), CGSize(width: 951, height: 669)] {
        for box in [size, CGSize(width: size.height, height: size.width)] {
            let normal = ReaderLayout(size: box)
            for status in [ReaderHinge.Status.unavailable, .unknown] {
                precondition(!normal.sideTools(status, safeHeight: box.height, trailing: 0))
            }
        }
    }
    let upright = ReaderLayout(size: CGSize(width: 669, height: 951),
                                division: CGRect(x: 0, y: 450, width: 669, height: 51),
                                active: true, posture: .partial)
    precondition(upright.shelfWidth(leading: 12, trailing: 22) == 635)
    for x in 405...495 {
        let book = ReaderLayout(size: CGSize(width: 951, height: 669),
                                division: CGRect(x: CGFloat(x), y: 0, width: 51, height: 669),
                                active: true, posture: .partial)
        precondition(book.shelfWidth(leading: 16, trailing: 84) + 16 == CGFloat(x))
        precondition(book.sideTools(.partial, safeHeight: 625, trailing: 84))
    }
    let outerTools = ReaderLayout(size: CGSize(width: 466, height: 678), posture: .closed)
    precondition(outerTools.sideTools(.closed, safeHeight: 610, trailing: 64))
    precondition(!outerTools.sideTools(.closed, safeHeight: 500, trailing: 64))
    let innerTools = ReaderLayout(size: CGSize(width: 951, height: 669), posture: .open)
    precondition(innerTools.sideTools(.open, safeHeight: 610, trailing: 64))
    let tallTools = ReaderLayout(size: CGSize(width: 669, height: 951), posture: .partial)
    precondition(!tallTools.sideTools(.partial, safeHeight: 900, trailing: 0))
    print("Control placement: 24 non-hinge and 4 Duo cases passed")
    // Exercise both ends and intermediate frames, not just the final page.
    for step in 0...100 {
        let moving = ComparisonPhase(progress: CGFloat(step) / 100, reduced: false)
        precondition(moving.cardOpacity == 0 || moving.fold == 1)
        let phase = ComparisonPhase(progress: CGFloat(step) / 100, reduced: true)
        precondition(phase.stageOpacity == 1 && phase.cardOpacity == 1 && phase.fold == 1)
    }
    let early = ComparisonPhase(progress: 0.08, reduced: false)
    precondition(abs(early.stageOpacity - 0.5) < 0.0001 && early.cardOpacity == 0)
    let late = ComparisonPhase(progress: 0.75, reduced: false)
    precondition(late.fold == 1 && late.cardOpacity > 0 && late.cardOpacity < 1)

    let wide = CGSize(width: 951, height: 669)
    let div = CGRect(x: 448, y: 0, width: 44, height: 669)
    let closed = ReaderLayout(size: wide, division: div, active: true, posture: .closed)
    precondition(!closed.spread && closed.fold == nil && closed.controlsOffset == 0)
    let half = ReaderLayout(size: wide, division: div, active: true, posture: .partial)
    let open = ReaderLayout(size: wide, division: div, posture: .open)
    let rotated = ReaderLayout(size: CGSize(width: 669, height: 951),
        division: CGRect(x: 0, y: 448, width: 669, height: 44), active: true, posture: .partial)
    precondition(!open.stacked && !half.stacked && rotated.stacked)
    precondition(open.foldInset == 0 && half.foldInset == 22 && rotated.foldInset == 22)
    for layout in [half, open, rotated] {
        let a = layout.leafSize(second: false), b = layout.leafSize(second: true)
        precondition(layout.spine == 470)
        precondition(layout.stacked ? a.height + b.height == 951 : a.width + b.width == 951)
        for n in 0...16 {
            let mesh = CurlMesh(progress: CGFloat(n)/16, grab: 0.82, layout: layout)
            let axis = layout.stacked ? 1 : 0
            for row in 0...CurlMesh.rows {
                let i = row * (CurlMesh.columns+1)
                precondition(abs(mesh.vertices[i].position[axis] * 951 - 470) < 0.001)
                let edge = mesh.vertices[i + CurlMesh.columns].position[axis]
                if n == 0 { precondition(abs(edge - 1) < 0.00001) }
                if n == 16 { precondition(abs(edge) < 0.00001) }
            }
        }
    }
    for anchor in 0..<12 {
        for layout in [closed, half, open, rotated, closed] {
            for mode in [ReadingMode.book, .notes, .atlas] {
                let second = false
                let pages = layout.pages(for: mode)
                if mode == .atlas && layout.spread && !layout.stacked {
                    let right = layout.pages(for: mode, second: true)
                    precondition(!right.spread && right.size.width == layout.size.width - layout.spine)
                    precondition(ReadingWindow(count: 12, spread: right.spread, anchor: anchor).base == anchor)
                }
                precondition(pages.spread == (layout.spread && mode == .book))
                let w = ReadingWindow(count: 12, spread: pages.spread, anchor: anchor)
                precondition(w.anchor == anchor && (w.base..<(w.base+w.step)).contains(anchor))
                if layout.comparison(mode) {
                    precondition(pages.size == layout.leafSize(second: second) && !pages.spread && w.base == anchor)
                    var entry = ReadingRecord(page: anchor)
                    entry.visit(w)
                    precondition(entry.seen == [anchor])
                }
            }
        }
    }
    func ribbon(_ page: Int, _ count: Int) -> Float {
        var record = ReadingRecord(page: page)
        record.toggleBookmark()
        return record.shelfBookmark(count: count).position
    }
    precondition(ReadingRecord().shelfBookmark(count: 12) == .unopened)
    precondition(ribbon(0, 1) == 0 && ribbon(0, 0) == 0)
    precondition(ribbon(-1, 12) == 1 && ribbon(15, 12) == -1)
    precondition(ribbon(3, 7) == 0)
    for i in 1..<12 { precondition(ribbon(i-1, 12) > ribbon(i, 12)) }
    print("Ribbon: endpoints, midpoint, clamping and travel passed")
    for spread in [true, false] {
        for count in 1...13 {
            for page in 0..<count {
                let a = ReadingWindow(count: count, spread: spread, anchor: page)
                guard let next = a.next else { continue }
                let b = ReadingWindow(count: count, spread: spread, anchor: next)
                precondition(a.leftFraction(turn: 1) == b.leftFraction(turn: 0))
                precondition(a.leftFraction(turn: 0.5) == b.leftFraction(turn: -0.5))
                precondition(a.leftFraction(turn: 0) == b.leftFraction(turn: -1))
            }
        }
    }
    print("Paper: forward and reverse thickness continuity passed")
    for spread in [false, true] {
        let w = ReadingWindow(count: 12, spread: spread, anchor: 4)
        let now = Date()
        for sign: CGFloat in [-1, 1] {
            let flight = PageLanding(start: now, from: sign * 0.25, projected: sign * 0.8, window: w)
            for advance in [true, false] {
                for v: CGFloat in [0, 0.5, 2, 100] {
                    let release = PageLanding(start: now, from: sign * 0.25,
                        projected: sign * (advance ? 0.8 : 0.08), window: w,
                        speed: sign * (advance ? v : -v))
                    precondition(release.target == (advance ? flight.target : nil))
                    if v > 0 && advance { precondition(release.duration < flight.duration) }
                    var last = release.from
                    for frame in 1...120 {
                        let point = release.progress(at: now.addingTimeInterval(release.duration * Double(frame) / 120))
                        precondition(abs(point - release.to) <= abs(last - release.to) + 1e-8)
                        precondition(abs(point) <= 1 && point * sign >= 0)
                        last = point
                    }
                    precondition(abs(last - release.to) < 1e-6)
                }
            }
            let at = now.addingTimeInterval(flight.duration / 2)
            let held = flight.progress(at: at)
            precondition(abs(held - 0.625 * sign) < 0.001)
            let pulled = PageLanding.combined(resumed: held, translation: -0.85 * sign)
            let reverse = PageLanding(start: at, from: pulled, projected: -0.8 * sign, window: w)
            precondition(reverse.target == (sign > 0 ? w.previous : w.next))
            let cancel = PageLanding(start: at, from: held, projected: -sign * 0.1, window: w)
            precondition(cancel.target == nil && cancel.progress(at: at.addingTimeInterval(1)) == 0)
        }
    }
    print("Reversal: four midpoint reversals and cancelled landings passed")
    for layout in [closed, open, rotated] {
        let w = ReadingWindow(count: 12, spread: layout.spread, anchor: 4)
        func vector(_ axis: CGFloat) -> CGSize {
            layout.stacked ? CGSize(width: 2, height: axis) : CGSize(width: axis, height: 2)
        }
        for sign: CGFloat in [-1, 1] {
            let flight = PageLanding(start: Date(), from: sign * 0.18, projected: sign * 0.75,
                                     window: w, speed: sign * 2)
            for tick in 1..<20 {
                let t = flight.start.addingTimeInterval(flight.duration * Double(tick) / 20)
                let held = flight.progress(at: t)
                let start = sign * 12
                let catchPoint = TurnPickup(amount: held, origin: vector(start), corner: 0.85)
                precondition(abs(catchPoint.progress(vector(start), in: layout) - held) < 1e-8)
                precondition(catchPoint.grip(0.15, translation: vector(start)) == 0.85)
                let factor: CGFloat = !layout.spread && held < 0 ? 1 : 2
                let zero = start + held * factor * layout.turnLength
                precondition(abs(catchPoint.progress(vector(zero), in: layout)) < 1e-8)
                let pulled = catchPoint.progress(vector(zero + sign * 60), in: layout)
                precondition(pulled * sign < 0)
                precondition(w.target(for: pulled) == (sign > 0 ? w.previous : w.next))
            }
        }
    }
    print("Pickup: 114 timed catches on single, facing and stacked leaves passed")
    // Intercept a landing halfway between two display ticks. A stale frame
    // must not overwrite the new grip or commit its pending destination.
    var catches = 0
    for layout in [closed, half, open, rotated] {
        let window = ReadingWindow(count: 12, spread: layout.spread, anchor: 3)
        for fps in [12.0, 15.0, 24.0] {
            for sign: CGFloat in [-1, 1] {
                for advance in [true, false] {
                    let start = Date(timeIntervalSinceReferenceDate: 0)
                    let flight = PageLanding(start: start, from: sign * 0.25,
                        projected: sign * (advance ? 0.8 : 0.05), window: window)
                    let frame = start.addingTimeInterval(1 / fps)
                    let event = start.addingTimeInterval(1.5 / fps)
                    let origin = CGSize(width: 7, height: 9)
                    let held = flight.pickup(at: event, translation: origin, corner: 0.85)
                    let point = held.progress(origin, in: layout)
                    precondition(abs(point - flight.progress(at: event)) < 1e-8)
                    precondition(abs(point - flight.progress(at: frame)) > 1e-5)
                    precondition(held.grip(0.15, translation: origin) == 0.85)
                    let delta = sign * 42
                    let pull = CGSize(width: origin.width + (layout.stacked ? 0 : delta),
                                      height: origin.height + (layout.stacked ? delta : 0))
                    precondition(abs(held.grip(0.15, translation: pull) - 0.15) < 1e-8)
                    precondition((point - held.progress(pull, in: layout)) * sign > 0)
                    let resumed = ReadingWindow(count: 12, spread: !layout.spread, anchor: window.anchor)
                    precondition(resumed.anchor == 3 && resumed.base == (layout.spread ? 3 : 2))
                    catches += 1
                }
            }
        }
    }
    precondition(catches == 48)
    print("Pickup: 48 between-frame catches at 12/15/24 Hz passed")
    let reversal = closed.dragProgress(CGSize(width: -0.8 * wide.width, height: 0), resuming: -0.6)
    precondition(abs(reversal - 0.1) < 0.0001)
    precondition(abs(closed.dragProgress(CGSize(width: 0.8 * wide.width, height: 0), resuming: reversal) + 0.6) < 0.0001)
    let folded = ReaderHinge(.partial, degrees: 70)
    let flat = ReaderHinge(.open, degrees: 180)
    precondition(folded.shadow(active: true) > flat.shadow(active: false))
    precondition(ReaderHinge(.unknown, degrees: .nan).degrees == nil)
    precondition(ReaderHinge(.closed, degrees: 0).shadow(active: true) == 0)
    print("Hinge: inactive and active axes, off-centre seam, 51 curl poses, 180 reading states passed")
}
