        // Ordinary-phone experiment only. Use AX for guidance, not as optical proof.
        // Only the caller before the recording marker may move the viewport.
        func seekParagraph8() -> Bool {
            let end = ProcessInfo.processInfo.systemUptime + 55
            var lastGap: CGFloat?
            var stalled = 0
            var reversals = 0
            var lastMove: CGFloat = 0
            for attempt in 0...24 {
                guard ProcessInfo.processInfo.systemUptime < end,
                      reader.state == .runningForeground, scroll.exists,
                      reader.scrollViews.count == 1 else { return false }
                let bounds = scroll.frame
                let view = reader.frame.intersection(bounds)
                guard !view.isNull, !view.isInfinite, view.height > 200, view.width > 100,
                      [view.minX, view.minY, view.width, view.height].allSatisfy({ $0.isFinite })
                else { return false }

                let query = reader.staticTexts.matching(identifier: "owned-ink-7")
                let count = query.count
                guard count <= 1 else { return false }
                let delta: CGFloat
                if count == 1 {
                    let row = query.firstMatch
                    let rect = row.frame
                    guard row.label == expected(7), !rect.isNull, !rect.isInfinite,
                          rect.height > 0, rect.width > 0,
                          [rect.minX, rect.minY, rect.width, rect.height].allSatisfy({ $0.isFinite })
                    else { return false }
                    let gap = rect.minY - view.minY
                    if gap >= 0 && gap <= 16 && firstReadable8() {
                        RunLoop.current.run(until: Date().addingTimeInterval(0.35))
                        if scroll.frame == bounds && row.frame == rect && firstReadable8() {
                            return ProcessInfo.processInfo.systemUptime < end
                        }
                        continue
                    }
                    if let old = lastGap, abs(gap - old) < 1 {
                        stalled += 1
                    } else {
                        stalled = 0
                    }
                    guard stalled < 3 else { return false }
                    lastGap = gap
                    // The fixture uses 16 pt row spacing. Aim halfway into that gap.
                    let error = gap - 8
                    let distance = min(view.height * 0.20, max(12 + CGFloat(stalled) * 4, abs(error)))
                    delta = error >= 0 ? -distance : distance
                } else {
                    // A lazy stack may omit #8. Only steer from an unambiguous
                    // visible fixture row. Never infer direction from absence alone.
                    var side = 0
                    for element in reader.staticTexts.allElementsBoundByIndex {
                        let id = element.identifier
                        guard id.hasPrefix("owned-ink-"),
                              let index = Int(id.dropFirst("owned-ink-".count)),
                              (0..<16).contains(index), element.frame.intersects(view)
                        else { continue }
                        guard index != 7, element.label == expected(index) else { return false }
                        let next = index < 7 ? -1 : 1
                        guard side == 0 || side == next else { return false }
                        side = next
                    }
                    guard side != 0 else { return false }
                    delta = CGFloat(side) * view.height * 0.16
                    lastGap = nil
                    stalled = 0
                }
                if delta * lastMove < 0 { reversals += 1 }
                guard attempt < 24, reversals <= 5, scroll.frame == bounds,
                      reader.frame.intersection(bounds) == view,
                      ProcessInfo.processInfo.systemUptime < end else { return false }
                let start = scroll.coordinate(withNormalizedOffset: .zero)
                    .withOffset(CGVector(dx: view.midX - bounds.minX, dy: view.midY - bounds.minY))
                let finish = start.withOffset(CGVector(dx: 0, dy: delta))
                print("EPUB8 seek", attempt, "dy", delta)
                start.press(forDuration: 0.1, thenDragTo: finish, withVelocity: .slow,
                            thenHoldForDuration: 0.25)
                lastMove = delta
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
            }
            return false
        }
        paragraph(0, mayScroll: false)
        guard seekParagraph8() else {
            XCTFail("EPUB #8 did not settle before close")
            return
        }
