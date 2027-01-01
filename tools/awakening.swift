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
let walk = args[3] == "--walk"
let samples = args.dropFirst(walk ? 4 : 3).map { Double($0)! }
let stream = try await input.loadTracks(withMediaType:.video)[0]
let reader = try AVAssetReader(asset:input)
let output = AVAssetReaderTrackOutput(track:stream, outputSettings:[
    kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA])
output.alwaysCopiesSampleData = false
reader.add(output)
let space = CGColorSpaceCreateDeviceRGB()
func cel(_ source:CVPixelBuffer, _ index:Int) {
    precondition(CVPixelBufferGetWidth(source)==1180 && CVPixelBufferGetHeight(source)==(walk ? 670 : 946), "Recheck crop for this recording")
    CVPixelBufferLockBaseAddress(source,.readOnly)
    defer { CVPixelBufferUnlockBaseAddress(source,.readOnly) }
    let bitmap = CGContext(data:CVPixelBufferGetBaseAddress(source),width:1180,height:walk ? 670 : 946,bitsPerComponent:8,
        bytesPerRow:CVPixelBufferGetBytesPerRow(source),space:space,
        bitmapInfo:CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue)!
    let picture = bitmap.makeImage()!.cropping(to:walk ? CGRect(x:110,y:64,width:960,height:540) : CGRect(x:62,y:180,width:1056,height:594))!
    let graded = arcadeGrade(picture)
    let file = out.appendingPathComponent("awakening-\(index).png")
    let dest = CGImageDestinationCreateWithURL(file as CFURL,UTType.png.identifier as CFString,1,nil)!
    CGImageDestinationAddImage(dest,graded,nil)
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
