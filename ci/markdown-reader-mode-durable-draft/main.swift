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
