import Foundation
@main struct AudioSessionOwnershipModelFixtures {
    @MainActor static func main() {
        typealias M = AudioSessionOwnershipModel
        let model = M(), other = M(), preview = UUID(), reader = UUID()
        let p = model.explicitPlay(voice: preview)!
        precondition(model.explicitPlay(voice: reader) == nil)
        precondition(model.activationResult(p, accepted: true))
        let utterance = model.nominate(p, kind: .speech)!
        precondition(model.nominate(p, kind: .studio) == nil)
        precondition(model.requestEnded(utterance, final: false))
        precondition(model.current == p && model.phase == .active)
        let pause = model.nominate(p, kind: .sentencePause)!
        precondition(!model.requestEnded(utterance, final: true))
        precondition(model.accepts(pause))
        precondition(model.requestEnded(pause, final: false))
        let clip = model.nominate(p, kind: .studio)!
        precondition(model.requestEnded(clip, final: true))
        precondition(model.phase == .ending && model.current == p)
        precondition(model.explicitPlay(voice: reader) == nil)
        precondition(model.releaseResult(p, confirmed: true))
        let r = model.explicitPlay(voice: reader)!
        precondition(model.activationResult(r, accepted: true))
        let reading = model.nominate(r, kind: .speech)!
        precondition(!model.beginEnd(p) && !model.releaseResult(p, confirmed: true))
        precondition(!model.requestEnded(clip, final: true))
        let foreign = other.explicitPlay(voice: reader)!
        precondition(!model.beginEnd(foreign) && model.accepts(reading))
        precondition(model.beginEnd(r))
        precondition(!model.accepts(reading) && !model.requestEnded(reading, final: true))
        precondition(!model.releaseResult(r, confirmed: false))
        precondition(model.phase == .hold && model.explicitPlay(voice: preview) == nil)
        precondition(!model.releaseResult(r, confirmed: true))
        let canceled = M(), pending = canceled.explicitPlay(voice: reader)!
        precondition(canceled.beginEnd(pending))
        precondition(!canceled.activationResult(pending, accepted: true))
        precondition(canceled.releaseResult(pending, confirmed: true))
        let failed = M(), failedPlay = failed.explicitPlay(voice: reader)!
        precondition(!failed.activationResult(failedPlay, accepted: false))
        precondition(failed.phase == .hold)
        precondition(failed.explicitPlay(voice: preview) == nil)
        print("DUO_AUDIO_SESSION_OWNERSHIP_ABSTRACT_MODEL_FIXTURE_OK")
    }
}
