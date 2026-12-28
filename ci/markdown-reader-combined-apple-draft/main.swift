import Foundation
let a = String(repeating: "1", count: 64)
let b = String(repeating: "2", count: 64)
let raw = Data([0xef,0xbb,0xbf]) + Data("# 原文\r\n".utf8)
func mustSource(_ view: MarkdownPreview.ViewData?, _ bytes: Data) {
    guard case let .source(s)? = view, Data(s.utf8) == bytes else { fatalError("mode/bytes") }
}
func mustAdaptive(_ view: MarkdownPreview.ViewData?) {
    guard case .adaptive(_)? = view else { fatalError("mode") }
}
typealias Rule = MarkdownReaderModeDecision
var choices: [String: Bool] = [:]
mustSource(try Rule.initial(bytes: raw, completedID: a, activeID: a, cancelled: false,
                           preference: choices[Rule.preferenceKey(a)]),raw)
let opt = try Rule.choose(.adaptive, bytes: raw, loadedID: a, activeID: a, cancelled: false)!
choices[opt.key] = opt.adaptive
mustAdaptive(opt.content)
mustAdaptive(try Rule.initial(bytes: raw, completedID: a, activeID: a, cancelled: false,
                             preference: choices[Rule.preferenceKey(a)]))
mustSource(try Rule.initial(bytes: raw, completedID: b, activeID: b, cancelled: false,
                           preference: choices[Rule.preferenceKey(b)]),raw)
let tooManyLines = Data(String(repeating: "字\n",count: 20000).utf8)
mustSource(try Rule.initial(bytes: tooManyLines, completedID: a, activeID: a, cancelled: false,
                           preference: choices[Rule.preferenceKey(a)]),tooManyLines)
var produced = false
var boundsRejected = false
do { if try Rule.choose(.adaptive, bytes: tooManyLines, loadedID: a, activeID: a, cancelled: false) != nil { produced=true } }
catch MarkdownPreview.Failure.bounds { boundsRejected = true }
precondition(boundsRejected && !produced && choices == [Rule.preferenceKey(a):true])
let different = try Rule.choose(.source, bytes: raw, loadedID: a, activeID: b, cancelled: false)
let cancelled = try Rule.choose(.source, bytes: raw, loadedID: a, activeID: a, cancelled: true)
let staleLoad = try Rule.initial(bytes: raw, completedID: a, activeID: b, cancelled: false, preference: true)
let cancelledLoad = try Rule.initial(bytes: raw, completedID: a, activeID: a, cancelled: true, preference: true)
precondition(different == nil && cancelled == nil && staleLoad == nil && cancelledLoad == nil)
precondition(Rule.preferenceKey(a) != Rule.preferenceKey(b))
precondition(raw == Data([0xef,0xbb,0xbf]) + Data("# 原文\r\n".utf8))
print("MARKDOWN READER MODE DECISIONS ONLY")
let staleA = MarkdownReaderRequest(bookID: a, token: UUID())
let oldB = MarkdownReaderRequest(bookID: b, token: UUID())
let freshA = MarkdownReaderRequest(bookID: a, token: UUID())
var current: MarkdownReaderRequest? = staleA
func gate(_ event: MarkdownReaderRequest?, _ visible: String, _ cancelled: Bool = false) -> Bool {
    MarkdownReaderRequest.admits(event, current: current, activeID: visible, cancelled: cancelled)
}
precondition(gate(staleA,a))
current = oldB
precondition(!gate(staleA,b) && gate(oldB,b))
current = freshA
precondition(!gate(staleA,a) && !gate(oldB,a) && gate(freshA,a))
for late in [staleA,oldB] {
    precondition(!gate(late,a)) // completion, failure, payment-free mode or close: all gated
}
precondition(!gate(freshA,a,true) && !gate(freshA,b) && !gate(nil,a))
if gate(freshA,a) { current = nil } // actual owned close invalidates before escape
precondition(!gate(freshA,a) && !gate(staleA,a) && !gate(oldB,a))
precondition(choices == [Rule.preferenceKey(a): true])
print("MARKDOWN UUID REQUEST ISOLATION PURE FIXTURE ONLY")

// Exercise the exact predicate before each modeled effect, including stale handlers.
struct EffectLedger {
    var loaded: MarkdownReaderRequest?
    var error = false
    var closes = 0
    var preferences: [String: Bool] = [:]
}
var effects = EffectLedger()
current = freshA
func completion(_ r: MarkdownReaderRequest, failed: Bool, cancelled: Bool = false) {
    guard gate(r, a, cancelled) else { return }
    if failed { effects.error = true } else { effects.loaded = r }
}
func closeEvent(_ r: MarkdownReaderRequest) {
    guard gate(r,a) else { return }
    current = nil
    effects.closes += 1
}
func chooseEvent(_ r: MarkdownReaderRequest, data: Data) {
    guard gate(r,a), effects.loaded == r,
          let selection = try? Rule.choose(.adaptive, bytes: data,
              loadedID: r.bookID, activeID: a, cancelled: false) else { return }
    effects.preferences[selection.key] = selection.adaptive
}
completion(staleA, failed: false)
completion(oldB, failed: true)
completion(freshA, failed: false, cancelled: true)
completion(freshA, failed: true, cancelled: true)
closeEvent(staleA)
chooseEvent(staleA, data: raw)
precondition(effects.loaded == nil && !effects.error && effects.closes == 0 && effects.preferences.isEmpty)
completion(freshA, failed: true)
precondition(effects.error && effects.preferences.isEmpty)
completion(freshA, failed: false)
precondition(effects.loaded == freshA && effects.preferences.isEmpty)
chooseEvent(freshA, data: tooManyLines)
precondition(effects.preferences.isEmpty)
chooseEvent(freshA, data: raw)
precondition(effects.preferences == [Rule.preferenceKey(a):true])
closeEvent(freshA)
completion(freshA, failed: false)
chooseEvent(freshA, data: raw)
closeEvent(freshA)
precondition(current == nil && effects.closes == 1 && effects.preferences == [Rule.preferenceKey(a):true])
print("MARKDOWN UUID EFFECT FIXTURE ONLY")
