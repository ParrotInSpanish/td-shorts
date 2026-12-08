// faces.swift <video> <step-seconds>
// Prints one line per sample: "<t> <cx> <cy> <w>" (face centre/width as frame fractions, top-left origin),
// or "<t> nan nan 0" when no face. Uses Apple Vision (no model download).
import AVFoundation
import Vision

let args = CommandLine.arguments
let url = URL(fileURLWithPath: args[1])
let step = Double(args[2]) ?? 0.25
let asset = AVURLAsset(url: url)
let dur = CMTimeGetSeconds(asset.duration)
let gen = AVAssetImageGenerator(asset: asset)
gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = CMTime(value: 1, timescale: 30)
gen.requestedTimeToleranceAfter = CMTime(value: 1, timescale: 30)
gen.maximumSize = CGSize(width: 960, height: 960)

var t = 0.0
var cpuOnly = false
while t < dur {
    var line = String(format: "%.3f nan nan 0", t)
    if let img = try? gen.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) {
        var req = VNDetectFaceRectanglesRequest()
        req.usesCPUOnly = cpuOnly
        do { try VNImageRequestHandler(cgImage: img, options: [:]).perform([req]) }
        catch {
            // the Neural Engine path can fail system-wide ("Could not build inference plan ... Too many open files",
            // seen 2026-11-19): every sample then came back empty. Fall back to the CPU for the rest of the run.
            if !cpuOnly {
                cpuOnly = true
                FileHandle.standardError.write("faces: Neural Engine failed, using the CPU\n".data(using: .utf8)!)
                req = VNDetectFaceRectanglesRequest(); req.usesCPUOnly = true
                try? VNImageRequestHandler(cgImage: img, options: [:]).perform([req])
            }
        }
        if let faces = req.results, let f = faces.max(by: { $0.boundingBox.width < $1.boundingBox.width }) {
            let b = f.boundingBox
            line = String(format: "%.3f %.4f %.4f %.4f", t, b.midX, 1 - b.midY, b.width)
        }
    }
    print(line)
    t += step
}
