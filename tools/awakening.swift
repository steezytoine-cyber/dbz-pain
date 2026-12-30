// Bake video-only cels from the supplied phone recording. Decode the video
// track once, with constant sprite anchors, independent of display refresh.
import Foundation
import AVFoundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
let input = AVURLAsset(url: URL(fileURLWithPath:args[1]))
let out = URL(fileURLWithPath:args[2])
let samples = args.dropFirst(3).map { Double($0)! }
let stream = try await input.loadTracks(withMediaType:.video)[0]
let reader = try AVAssetReader(asset:input)
let output = AVAssetReaderTrackOutput(track:stream, outputSettings:[
    kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA])
output.alwaysCopiesSampleData = false
reader.add(output)
let space = CGColorSpaceCreateDeviceRGB()
let W = 480, H = 270
let rgb = CGImageAlphaInfo.premultipliedLast.rawValue
let canvas = CGContext(data:nil,width:W,height:H,bitsPerComponent:8,bytesPerRow:W*4,space:space,bitmapInfo:rgb)!
canvas.interpolationQuality = .high
func cel(_ source:CVPixelBuffer, _ index:Int) {
    precondition(CVPixelBufferGetWidth(source)==1180 && CVPixelBufferGetHeight(source)==946, "Recheck crop for this recording")
    CVPixelBufferLockBaseAddress(source,.readOnly)
    defer { CVPixelBufferUnlockBaseAddress(source,.readOnly) }
    let bitmap = CGContext(data:CVPixelBufferGetBaseAddress(source),width:1180,height:946,bitsPerComponent:8,
        bytesPerRow:CVPixelBufferGetBytesPerRow(source),space:space,
        bitmapInfo:CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue)!
    let picture = bitmap.makeImage()!.cropping(to:CGRect(x:62,y:180,width:1056,height:594))!
    canvas.draw(picture,in:CGRect(x:0,y:0,width:W,height:H))
    let bytes = canvas.data!.assumingMemoryBound(to:UInt8.self)
    for y in 0..<H {
        let scan = y%3 == 2 ? 0.83 : 1.0
        for x in 0..<W {
            let n = 4*(y*W+x)
            // A fixed print screen keeps the grain from crawling on holds.
            let dot = ((x ^ y)&1)*5 - 2
            for k in 0..<3 {
                let v = (Int(bytes[n+k])-112)*110/100+112+dot
                bytes[n+k] = UInt8(clamping:Int(Double((v/8)*8)*scan))
            }
        }
    }
    let file = out.appendingPathComponent("awakening-\(index).png")
    let dest = CGImageDestinationCreateWithURL(file as CFURL,UTType.png.identifier as CFString,1,nil)!
    CGImageDestinationAddImage(dest,canvas.makeImage()!,nil)
    precondition(CGImageDestinationFinalize(dest))
}
reader.timeRange = CMTimeRange(start:CMTime(seconds:samples.first!-0.2, preferredTimescale:600),end:try await input.load(.duration))
guard reader.startReading() else { fatalError(String(describing:reader.error)) }
var i = 0
while i < samples.count, let sample = output.copyNextSampleBuffer() {
    let t = CMSampleBufferGetPresentationTimeStamp(sample).seconds
    if t >= samples[i] {
        autoreleasepool { cel(CMSampleBufferGetImageBuffer(sample)!,i) }
        i += 1
    }
}
reader.cancelReading()
precondition(i == samples.count, "Incomplete recording")
