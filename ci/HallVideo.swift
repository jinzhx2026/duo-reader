import Foundation
import AVFoundation

let replay = CommandLine.arguments.count == 2
let root = URL(fileURLWithPath: replay ? CommandLine.arguments[1] : "citation-proof")
let video = AVURLAsset(url: root.appendingPathComponent("continuous.mp4"))
let epoch = Double(try String(contentsOf: root.appendingPathComponent("epoch"), encoding: .utf8))!
let rows = try String(contentsOf: root.appendingPathComponent("grid.txt"), encoding: .utf8).split(separator: "\n").map { $0.split(separator: " ") }
func distance(_ a: [UInt8], _ b: [UInt8]) -> Double {
    var sum = 0
    for i in a.indices { sum += abs(Int(a[i]) - Int(b[i])) }
    return Double(sum) / Double(a.count)
}
for phase in ["cold", "warm"] {
    let refs = rows.filter { $0[1] == phase }
    guard refs.count == 2 && refs[0][2] == "door" && refs[1][2] == "hall" else {
        if replay { print("F03 UNVERIFIED missing reference", phase); continue }
        throw NSError(domain: "Missing reference", code: 2)
    }
    let door = [UInt8](Data(base64Encoded: String(refs[0][7]))!)
    let hall = [UInt8](Data(base64Encoded: String(refs[1][7]))!)
    let span = distance(door, hall)
    precondition(span > 10 && door.count == 768 && hall.count == 768)
    let start = max(0, Double(refs[0][3])! - epoch - 5)
    let stop = Double(refs[1][4])! - epoch + 5
    let reader = try AVAssetReader(asset: video)
    let output = AVAssetReaderTrackOutput(track: video.tracks(withMediaType: .video)[0],
        outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
    output.alwaysCopiesSampleData = false
    reader.add(output)
    reader.timeRange = CMTimeRange(start: CMTime(seconds: start, preferredTimescale: 600),
                                   end: CMTime(seconds: stop, preferredTimescale: 600))
    precondition(reader.startReading())
    var samples = [(Double, Double, Double)]()
    while let sample = output.copyNextSampleBuffer() {
        guard let buffer = CMSampleBufferGetImageBuffer(sample) else { continue }
        CVPixelBufferLockBaseAddress(buffer, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(buffer, .readOnly) }
        let w = CVPixelBufferGetWidth(buffer), h = CVPixelBufferGetHeight(buffer)
        let stride = CVPixelBufferGetBytesPerRow(buffer)
        let bytes = CVPixelBufferGetBaseAddress(buffer)!.assumingMemoryBound(to: UInt8.self)
        var grid = [UInt8]()
        for y in 2..<18 {
            for x in 2..<18 {
                let offset = y * h / 20 * stride + x * w / 20 * 4
                for j in [2, 1, 0] { grid.append(bytes[offset+j]) }
            }
        }
        samples.append((CMSampleBufferGetPresentationTimeStamp(sample).seconds, distance(grid, door), distance(grid, hall)))
    }
    precondition(reader.status == .completed)
    if !replay { try samples.map { "\($0.0) \($0.1) \($0.2)" }.joined(separator: "\n").write(
        to: root.appendingPathComponent(phase + ".distances"), atomically: true, encoding: .utf8) }
    if replay {
        print("F03 WINDOW", phase, start, stop, "span", span, "frames", samples.count)
        for item in samples.prefix(1) + samples.suffix(1) { print("F03 boundary", item) }
        for key in [1,2] {
            if let best = samples.min(by: { (key == 1 ? $0.1 : $0.2) < (key == 1 ? $1.1 : $1.2) }) {
                print("F03 closest", key, best)
            }
        }
        if let candidate = samples.firstIndex(where: { $0.2 < span * 0.35 }) {
            for i in max(0,candidate-5)..<min(samples.count,candidate+6) {
                print("F03 adjacent", phase, i, samples[i])
            }
            if let last = samples.prefix(candidate).last(where: { $0.1 < span * 0.35 }) {
                print("F03 observed", phase, "lastDoor", last.0, "singleCandidate", samples[candidate].0)
            }
        }
        let prior = root.appendingPathComponent(phase + ".distances")
        if let data = try? String(contentsOf: prior, encoding: .utf8) {
            print("F03 archived distances", data.split(separator: "\n").count)
        }
    }
    let threshold = span * 0.35
    var lastDoor: Double?
    var firstHall: Double?
    for i in samples.indices {
        if samples[i].1 < threshold { lastDoor = samples[i].0 }
        if lastDoor != nil && i+1 < samples.count && samples[i].2 < threshold && samples[i+1].2 < threshold {
            firstHall = samples[i].0
            break
        }
    }
    print("F03 VIDEO", phase, "samples", samples.count, "span", span, "minDoor", samples.map { $0.1 }.min() ?? -1,
          "minHall", samples.map { $0.2 }.min() ?? -1)
    guard let a = lastDoor, let b = firstHall, a < b else {
        if replay { print("F03 UNVERIFIED transition", phase); continue }
        throw NSError(domain: "No verified transition", code: 1)
    }
    print("F03 VIDEO", phase, "lastDoorPTS", a, "firstHallLikePTS", b, "transitionMs", (b-a)*1000)
}
