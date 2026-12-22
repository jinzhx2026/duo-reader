import Foundation

struct AtlasComparison {
    var first = "港口清晨"
    var second = "码头黄昏"
    var insight: String
}
@MainActor enum SystemLanguageModel {
    enum Reason { case appleIntelligenceNotEnabled, modelNotReady, deviceNotEligible }
    enum Status { case available, unavailable(Reason) }
    struct Model {
        var availability = Status.available
        var chinese = true
        func supportsLocale(_ locale: Locale) -> Bool { chinese && locale.identifier == "zh-Hans" }
    }
    static var `default` = Model()
}
@MainActor struct LanguageModelSession {
    struct Response { let content: AtlasComparison }
    enum Fault: Error { case unavailable }
    static var prompts: [String] = []
    static var waiting: [CheckedContinuation<Response, Error>] = []
    let instructions: String
    func respond(to prompt: String, generating: AtlasComparison.Type) async throws -> Response {
        Self.prompts.append(prompt)
        return try await withCheckedThrowingContinuation { Self.waiting.append($0) }
    }
    static func finish(_ answer: AtlasComparison?) {
        let pending = waiting.removeFirst()
        if let answer { pending.resume(returning: Response(content: answer)) }
        else { pending.resume(throwing: Fault.unavailable) }
    }
}

@MainActor final class Card {
    let a = "港口清晨，渔船离岸。"
    let b = "码头黄昏，帆船归来。"
    var enabled = true
    /*STATE*/
    var blocked: String? { /*BLOCK*/ }
    var visible: String { blocked == nil ? result : "" }

    func setEnabled(_ value: Bool) {
        enabled = value
        /*CHANGE*/
    }
    func click() {
        precondition(blocked == nil)
        /*CLICK*/
    }
    func run() async {
        /*TASK*/
    }
    func begin() async -> Task<Void, Never> {
        let prior = LanguageModelSession.prompts.count
        click()
        let job = Task { await self.run() }
        while LanguageModelSession.prompts.count == prior { await Task.yield() }
        precondition(LanguageModelSession.prompts.last == "甲文：\(a)\n乙文：\(b)")
        return job
    }
}

@main @MainActor struct Probe {
    static func main() async {
        typealias Model = SystemLanguageModel
        typealias Local = LanguageModelSession
        let normal = Card()
        await normal.run()
        normal.setEnabled(false)
        await normal.run()
        precondition(normal.blocked != nil && Local.prompts.isEmpty)
        normal.setEnabled(true)
        for reason in [Model.Reason.deviceNotEligible, .appleIntelligenceNotEnabled, .modelNotReady] {
            Model.default.availability = .unavailable(reason)
            precondition(normal.blocked != nil)
            await normal.run()
        }
        Model.default.availability = .available
        Model.default.chinese = false
        precondition(normal.blocked != nil && Local.prompts.isEmpty)
        Model.default.chinese = true
        print("E07 blocked states and idle: zero requests")
        let valid = AtlasComparison(insight: "两段都写船只，一出一归。")
        let job = await normal.begin()
        Local.finish(valid)
        await job.value
        precondition(normal.visible.contains(valid.insight) && !normal.busy && Local.prompts.count == 1)

        let cancel = await normal.begin()
        normal.click()
        Local.finish(valid)
        await cancel.value
        precondition(normal.visible.isEmpty && !normal.busy)
        let failed = await normal.begin()
        Local.finish(nil)
        await failed.value
        precondition(normal.visible.contains("未完成") && normal.a.contains(valid.first) && normal.b.contains(valid.second))
        let invalid = await normal.begin()
        Local.finish(AtlasComparison(first: "凭空杜撰", insight: "错误"))
        await invalid.value
        precondition(normal.visible.contains("未能核对引文"))
        print("E07 active, cancel, failure and invalid quote PASS")

        var passed = true
        for early in [false, true] {
            let card = Card()
            let previous = Local.prompts.count
            let old = await card.begin()
            card.setEnabled(false)
            precondition(card.blocked != nil && card.visible.isEmpty)
            if early { card.setEnabled(true) }
            // Do not cancel the task: force an uncooperative model to return.
            Local.finish(valid)
            await old.value
            if !early { card.setEnabled(true) }
            let ok = card.visible.isEmpty && !card.busy && card.request == nil && Local.prompts.count == previous + 1
            print("E07 reenabled before completion", early, "stale visible", !card.visible.isEmpty, ok ? "PASS" : "FAIL")
            if !ok { passed = false }
        }
        if !passed { exit(1) }

        let next = Card()
        let old = await next.begin()
        next.setEnabled(false)
        next.setEnabled(true)
        let count = Local.prompts.count
        let new = await next.begin()
        Local.finish(valid)
        await old.value
        precondition(next.busy && next.visible.isEmpty)
        let fresh = AtlasComparison(insight: "新请求的对照结果。")
        Local.finish(fresh)
        await new.value
        precondition(!next.busy && next.visible.contains(fresh.insight) && Local.prompts.count == count + 1)
        print("E07 explicit new request survives old completion PASS")
    }
}
