// cutout: lift the foreground subject out of an image (Apple Vision, macOS 14+, no model download).
//   swiftc -O cutout.swift -o cutout
//   ./cutout in.jpg out.png            -> transparent PNG of all foreground instances, cropped to the subject
import AppKit
import CoreImage
import Foundation
import Vision

let args = CommandLine.arguments
guard args.count >= 3 else {
  FileHandle.standardError.write("usage: cutout <in-image> <out.png>\n".data(using: .utf8)!)
  exit(2)
}
let inURL = URL(fileURLWithPath: args[1])
let outURL = URL(fileURLWithPath: args[2])
guard let ci = CIImage(contentsOf: inURL, options: [.applyOrientationProperty: true]) else {
  FileHandle.standardError.write("cannot read \(args[1])\n".data(using: .utf8)!)
  exit(1)
}
let handler = VNImageRequestHandler(ciImage: ci)
let req = VNGenerateForegroundInstanceMaskRequest()
do {
  try handler.perform([req])
  guard let obs = req.results?.first else {
    FileHandle.standardError.write("no foreground subject found\n".data(using: .utf8)!)
    exit(3)
  }
  let buf = try obs.generateMaskedImage(ofInstances: obs.allInstances, from: handler, croppedToInstancesExtent: true)
  let out = CIImage(cvPixelBuffer: buf)
  let ctx = CIContext()
  guard let cs = CGColorSpace(name: CGColorSpace.sRGB) else { exit(1) }
  try ctx.writePNGRepresentation(of: out, to: outURL, format: .RGBA8, colorSpace: cs)
  print("{\"out\": \"\(outURL.path)\", \"width\": \(Int(out.extent.width)), \"height\": \(Int(out.extent.height)), \"instances\": \(obs.allInstances.count)}")
} catch {
  FileHandle.standardError.write("vision error: \(error)\n".data(using: .utf8)!)
  exit(1)
}
