import AVFoundation
import CoreVideo
import CoreMedia
import Foundation

struct Device: Decodable { let pixels: [Int] }
let directory = URL(fileURLWithPath: "docx-provenance-proof", isDirectory: true)
let phone = try JSONDecoder().decode(Device.self, from: Data(contentsOf: directory.appendingPathComponent("phone.json")))
for stem in ["01-provenance"] {
    let asset = AVURLAsset(url: directory.appendingPathComponent(stem + ".mp4"))
    let tracks = asset.tracks(withMediaType: .video)
    guard tracks.count == 1,
          let formats = tracks[0].formatDescriptions as? [CMFormatDescription],
          !formats.isEmpty,
          formats.allSatisfy({ CMFormatDescriptionGetMediaSubType($0) == kCMVideoCodecType_HEVC })
    else { fatalError("Missing or ambiguous HEVC video") }
    let reader = try AVAssetReader(asset: asset)
    let output = AVAssetReaderTrackOutput(track: tracks[0], outputSettings: [
        kCVPixelBufferPixelFormatTypeKey as String: Int(kCVPixelFormatType_32BGRA)
    ])
    output.alwaysCopiesSampleData = false
    guard reader.canAdd(output) else { fatalError("Unsupported \(stem)") }
    reader.add(output)
    guard reader.startReading() else { fatalError("Unreadable \(stem)") }
    var count = 0
    var last: Double?
    var maxGap = 0.0
    while let sample = output.copyNextSampleBuffer() {
        guard let image = CMSampleBufferGetImageBuffer(sample),
              [CVPixelBufferGetWidth(image), CVPixelBufferGetHeight(image)] == phone.pixels
        else { fatalError("Unexpected decoded LCD dimensions") }
        let t = CMSampleBufferGetPresentationTimeStamp(sample).seconds
        guard t.isFinite else { fatalError("Invalid PTS") }
        if let previous = last {
            maxGap = max(maxGap, t - previous)
            guard t > previous else { fatalError("Non-increasing PTS") }
        }
        print(stem, count, t)
        last = t
        count += 1
    }
    guard reader.status == .completed, count > 1 else { fatalError("Incomplete decode: \(stem)") }
    print("DECODED", stem, count, "maxGap", maxGap, "codec", "hevc")
}
