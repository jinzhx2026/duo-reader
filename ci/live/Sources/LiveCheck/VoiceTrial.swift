import Foundation

// No device performance is inferred from these simulator measurements.
enum VoiceTrial {
    struct Row: Codable {
        let run, threads, index: Int
        let locale: String
        let load, compute, duration, lead: Double
        let samples: Int
        let thermal: Int
    }

    static func run(root: URL) async throws {
        let clock = { ProcessInfo.processInfo.systemUptime }
        let txt = try ImportedBook.open(root.appendingPathComponent("DuoReader/ImportProof.txt"))
        var items = txt.paragraphs.flatMap(LocalNarrator.phrases).map { ("en-US", $0) }
        items += [("ja", "駅の時計は、午後三時を指していました。"),
                  ("es", "La brisa de la tarde movía las hojas del jardín.")]
        let output = root.appendingPathComponent("audition")
        var rows: [Row] = []
        let coreML = FileManager.default.fileExists(atPath: root.appendingPathComponent("coreml-mode").path)
        if coreML { items = [items[0], items[1], items[0], items[items.count-2], items[items.count-1]] }
        let trials: [Int] = coreML ? [2] : [2,1,1,2]
        for run in trials.indices {
            let threads = trials[run]
            let engine = LocalNarrator(threads: threads, fixedSeed: 42)
            let t = clock()
            try await engine.prepare(from: root.appendingPathComponent("models", isDirectory: true))
            let load = clock()-t
            var clips = [NarrationPCM]()
            for (index, pair) in items.enumerated() {
                try Task.checkCancellation()
                #if os(iOS)
                let thermal = ProcessInfo.processInfo.thermalState.rawValue
                #else
                let thermal = -1
                #endif
                let start = clock()
                let raw = try await engine.render(pair.1, language: pair.0)
                let clip = NarrationPCM(raw.samples, rate: raw.sampleRate, endsParagraph: false)
                let compute = clock()-start
                let first = clip.samples.firstIndex { abs($0) > 0.005 } ?? clip.samples.count
                rows.append(Row(run: run, threads: threads, index: index, locale: pair.0, load: load,
                                compute: compute, duration: clip.duration, lead: Double(first)/Double(clip.sampleRate),
                                samples: clip.samples.count, thermal: thermal))
                clips.append(clip)
            }
            for (i, clip) in clips.enumerated() {
                try clip.write(to: output.appendingPathComponent("trial-\(run)-\(i).wav"))
            }
            let total = rows.filter { $0.run == run }.reduce(0.0) { $0 + $1.compute }
            print("TRIAL", run, threads, load, total)
            try JSONEncoder().encode(rows).write(to: output.appendingPathComponent("trials.json"), options: .atomic)
        }
    }
}
