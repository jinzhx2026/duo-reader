"""Instrument a disposable local Swift package only. Never edit a user installation."""
from pathlib import Path

root = Path("ci/native")
source = root / "FluidAudio/Sources/FluidAudio/TTS/Supertonic3/Pipeline/Synthesize/Supertonic3Synthesizer.swift"
manifest = root / "Package.swift"


def once(s, anchor, replacement):
    if s.count(anchor) != 1:
        raise ValueError("Unexpected pinned source: " + anchor)
    return s.replace(anchor, replacement)


def instrument(s):
    s = once(s, "let (idsBatch, maskBatch)", """let profileClock = { ProcessInfo.processInfo.systemUptime }
        let started = profileClock()
        let mode = ProcessInfo.processInfo.environment["VOICE_SHAPE"] ?? "base"
        let (idsBatch, maskBatch)""")
    s = once(s, "let textLen = ids.count", """let textLen = mode == "text" ? max(48, ids.count) : ids.count""")
    s = once(s, "let ids32 = ids.map { Int32(clamping: $0) }",
             "let ids32 = ids.map { Int32(clamping: $0) } + [Int32](repeating: 0, count: textLen - ids.count)")
    s = once(s, "let maskFlat = mask[0]", "let maskFlat = mask[0] + [Float](repeating: 0, count: textLen - ids.count)")
    s = once(s, "latentDim: cfg.ttl.latentDim)", """latentDim: cfg.ttl.latentDim,
                rng: {
                    state = state &* 6364136223846793005 &+ 1442695040888963407
                    return Float(state >> 40) / 16777216
                })""")
    s = once(s, "let cfg = await store.config", """var state: UInt64 = UInt64(ProcessInfo.processInfo.environment["VOICE_SEED"] ?? "42") ?? 42
        let cfg = await store.config""")
    s = once(s, "let (vectorEstimator, padLen) = try await store.vectorEstimator(forLatentLength: trueLen)",
             """let (vectorEstimator, modelLen) = try await store.vectorEstimator(forLatentLength: trueLen)
        let padLen = mode == "latent" ? max(40, modelLen) : (mode == "min32" ? max(32, modelLen) : modelLen)
        print("SHAPE", mode, ids.count, textLen, trueLen, padLen)""")
    for anchor, name in [("let dpOut =", "dpStart"), ("let textEncOut =", "encStart"),
                         ("var state: UInt64", "samplerStart"), ("for step in 0..<totalSteps", "veStart"),
                         ("let vocoderLatent:", "trimStart"), ("let vocoderOut =", "vocStart"),
                         ("let wavSamples =", "outputStart")]:
        s = once(s, anchor, "let "+name+" = profileClock()\n        "+anchor)
    s = once(s, "return (trimmed, firstDuration)", """print("PROFILE", dpStart-started, encStart-dpStart, samplerStart-encStart,
              veStart-samplerStart, trimStart-veStart, vocStart-trimStart, outputStart-vocStart, profileClock()-outputStart)
        return (trimmed, firstDuration)""")
    return s


if __name__ == "__main__":
    local = once(manifest.read_text(), '.package(url: "https://github.com/FluidInference/FluidAudio.git",\n                 '
                 'revision: "7c22cc6131a618302283e6c13f92e7d66e432ddc", traits: ["TTS"])',
                 '.package(path: "FluidAudio", traits: ["TTS"])')
    code = instrument(source.read_text())
    source.write_text(code)
    manifest.write_text(local)
