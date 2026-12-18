import Foundation
import FluidAudio
import CoreML
import NaturalLanguage
import AVFoundation

func now() -> Double { ProcessInfo.processInfo.systemUptime }
func write(_ samples: [Float], to url: URL) throws {
    let format = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 1)!
    let file = try AVAudioFile(forWriting: url, settings: format.settings)
    let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(samples.count))!
    buffer.frameLength = buffer.frameCapacity
    samples.withUnsafeBufferPointer { src in
        buffer.floatChannelData![0].update(from: src.baseAddress!, count: samples.count)
    }
    try file.write(from: buffer)
}

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let style = try Supertonic3VoiceStyle.load(from: root.appendingPathComponent("F1.json"))
let start = now()
let engine = try await Supertonic3Manager.downloadAndCreate(computeUnits: .cpuOnly, vectorEstimator: .fp16Dynamic)
print("NATIVE macOS CPU download and initialization", now()-start)
let request = now()
let input = try ImportedBook.open(root.appendingPathComponent("DuoReader/ImportProof.txt"))
var content = [(String, String)]()
for paragraph in input.paragraphs {
    let tokenizer = NLTokenizer(unit: .sentence)
    tokenizer.string = paragraph
    for span in tokenizer.tokens(for: paragraph.startIndex..<paragraph.endIndex) {
        content.append(("en", String(paragraph[span])))
    }
}
precondition(content.count == 7)
content += [("ja","駅の時計は、午後三時を指していました。"), ("es","La brisa de la tarde movía las hojas del jardín.")]
let digits = String(input.paragraphs[0].filter { $0.isASCII && $0.isNumber })
precondition(digits.count == 4)
let seek = ("en", "We found a new key for room " + digits + " upstairs.")
content.append(seek)
for _ in 0..<2 {
    content.append(content[0])
    content.append(content[6])
    content.append(seek)
}
let profile = ProcessInfo.processInfo.environment["VOICE_SHAPE"]
let seed = ProcessInfo.processInfo.environment["VOICE_SEED"]
if let seed, let profile {
    precondition(["base","min32","latent"].contains(profile))
    precondition(["42","917"].contains(seed))
    RoomSpeech.verify()
    let numbers = ["We found a new key for room 6127 upstairs.", "Our room number was 1301.", seek.1]
    content = [content[0], content[6], ("en","The boat was almost home!"), ("en","The boat was almost home now."),
               ("en","The boat was almost there."), ("en","The boat was almost ready."),
               ("en","The boat was almost lost."), ("en","The boat was almost safe."),
               ("en","The boat was almost full."), ("en","The boat was almost here."),
               ("ja","また明日。"), ("es","Hasta mañana."), ("fr","À demain."), ("de","Bis morgen."),
               ("ko","내일 봐요."), ("pt","Até amanhã."), ("it","A domani.")]
    for phrase in numbers {
        let spoken = RoomSpeech.spoken(phrase, language: "en")
        precondition(spoken != phrase)
        content.append(("en",phrase))
        content.append(("en",spoken))
    }
    // Keep the first 23 indices stable for replay of the original grid.
    // Vary natural phrasing only. Measure actual frame counts after synthesis.
    let candidates = [
        "The boat was nearly home.", "The boat was almost back.",
        "The boat was almost empty.", "The boat was still at sea.",
        "The boat was drifting home.", "The boat was out of sight.",
        "We were almost home now.", "We saw the lights ahead.",
        "We saw a light on shore.", "We saw the light again.",
        "The tide was coming in.", "The waves were getting high.",
        "The rain was nearly over.", "The rain had finally stopped.",
        "A bell rang in the fog.", "The wind began to rise.",
        "The sun was setting now.", "The sun was almost down.",
        "We heard the captain laugh.", "The harbor was in sight."
    ]
    for phrase in candidates { content.append(("en", phrase)) }
    // Derive paired cases from the fresh book so all six processes agree.
    let value = Int(digits)!
    let extra = [String(format: "%04d", value % 1000),
                 String(format: "%04d", (value + 3571) % 10000),
                 String(format: "%04d", (value + 7283) % 10000)]
    for room in extra {
        let phrase = "The key was for room " + room + "."
        content.append(("en", phrase))
        content.append(("en", RoomSpeech.spoken(phrase, language: "en")))
    }
    precondition(content.count == 49)
    print("TRIAL", profile, seed, digits)
} else if let profile {
    precondition(["base","latent","text"].contains(profile))
    let target = content[6]
    content = [content[0], target, ("en","The train was near home."), ("en","The boat was almost here."),
               ("en","The boat was almost home!"), ("en","We saw a light at night."),
               ("en","The boat was almost home now."), ("en","The boat was home."),
               ("en","It was cold."), ("en","The rain was almost over."), seek, target, content[7], content[8]]
}
var clips = [[Float]]()
for (index, item) in content.enumerated() {
    let begin = now()
    let (samples, _) = try await engine.synthesize(text: item.1, language: item.0,
                                                   style: style, totalSteps: 10, speed: 1)
    let compute = now()-begin
    precondition(samples.count > 4410 && samples.allSatisfy { $0.isFinite })
    let first = samples.firstIndex { abs($0) > 0.005 }!
    print("NATIVE", index, item.0, "COMPUTE", compute, "TIME", now()-request,
          "LENGTH", Double(samples.count)/44100, "LEAD", Double(first)/44100, item.1)
    clips.append(samples)
}
let prefix = (profile ?? "native") + (seed.map { "_" + $0 } ?? "")
for (i, samples) in clips.enumerated() {
    try write(samples, to: root.appendingPathComponent("audition/\(prefix)-\(i).wav"))
}
