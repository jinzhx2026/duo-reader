"""Exact prior DOCX diagnostic source completion predicate, no product activation."""
import hashlib
PRE='5511816859a05c3d3ef3e67c2b2fd87753b185b43848d136f4da2564ff4a7396'
PURE='77956f1afeb934220c76ddc456588bddcc3b2fcfa77fd110cc7b2d9ac34e0dc7'
ANCHOR='''    static func candidate(_ anchor: Int?, _ active: Bool, _ idle: Bool,'''
HELPER='''    // A preferred row can be visible before the requested scroll is applied.
    // Completion needs the first actually visible row, not the preference.
    static func restorationReached(_ rows: [Int: CGRect], _ viewport: CGRect,
                                   _ target: Int, em: CGFloat = 20) -> Bool {
        anchor(rows, viewport, nil, em: em) == target
    }

'''
OLD='''                                if readingAnchor == target {
                                    pendingPositionRestore = nil
                                    return
                                }'''
NEW='''                                if VisibleReading.restorationReached(rowBounds, readingBounds, target, em: paragraphEm) {
                                    pendingPositionRestore = nil
                                    return
                                }'''
END='''                                do { try await Task.sleep(for: .milliseconds(200)) }
                                catch { return }
                            }
                        }
                        .onChange(of: readingAnchor)'''
NEW_END='''                                do { try await Task.sleep(for: .milliseconds(200)) }
                                catch { return }
                            }
                            // Budget exhausted (e.g. a short final page cannot top-align).
                            // End retries only; keep the requested paragraph and saved reading.
                            if !Task.isCancelled, !closing, requestedParagraph == target,
                               pendingPositionRestore == target {
                                pendingPositionRestore = nil
                            }
                        }
                        .onChange(of: readingAnchor)'''
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def once(s,a,b):
 need(s.count(a)==1,'exact source anchor');return s.replace(a,b)
def transform(raw):
 need(sha(raw) in (PRE,PURE),'exact historical position source input')
 s=raw.decode();s=once(s,ANCHOR,HELPER+ANCHOR);s=once(s,OLD,NEW);s=once(s,END,NEW_END)
 return s.encode()
