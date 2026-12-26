import AVFoundation
import CoreVideo
import Foundation

// Decode every video sample in presentation order without modifying any file.
let directory = URL(fileURLWithPath: "citation-proof", isDirectory: true)
let clips = [("01-export",1398,2034), ("02-import",1398,2034),
             ("03-transition-inner",2007,2853), ("03-transition-cover",1398,2034)]
var metadata: [String: [String: Double]] = [:]
for (stem,width,height) in clips {
    let asset = AVURLAsset(url: directory.appendingPathComponent(stem + ".mp4"))
    let tracks = asset.tracks(withMediaType: .video)
    guard tracks.count == 1 else { fatalError("Missing or ambiguous original video: \(stem)") }
    let track = tracks[0]
    let start = track.timeRange.start.seconds
    let duration = track.timeRange.duration.seconds
    let assetDuration = asset.duration.seconds
    guard start.isFinite, duration.isFinite, assetDuration.isFinite, duration > 0,
          assetDuration > 0 else { fatalError("Invalid original timeline: \(stem)") }
    let reader = try AVAssetReader(asset: asset)
    let output = AVAssetReaderTrackOutput(track: track, outputSettings: [
        kCVPixelBufferPixelFormatTypeKey as String: Int(kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange)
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
              CVPixelBufferGetWidth(image) == width, CVPixelBufferGetHeight(image) == height
        else { fatalError("Unexpected original LCD dimensions: \(stem)") }
        let t = CMSampleBufferGetPresentationTimeStamp(sample).seconds
        guard t.isFinite else { fatalError("Invalid original PTS") }
        if let previous = last {
            guard t > previous else { fatalError("Non-increasing original PTS: \(stem)") }
            maxGap = max(maxGap, t - previous)
        }
        print(stem, count, t)
        last = t
        count += 1
    }
    guard reader.status == .completed, count > 1 else { fatalError("Incomplete original decode: \(stem)") }
    print("DECODED", stem, count, "maxGap", maxGap)
    metadata[stem] = ["width":Double(width), "height":Double(height),
                      "trackStart":start, "trackDuration":duration, "assetDuration":assetDuration]
}
let data = try JSONSerialization.data(withJSONObject: metadata, options: .sortedKeys)
try data.write(to: directory.appendingPathComponent("media.json"), options: .withoutOverwriting)
