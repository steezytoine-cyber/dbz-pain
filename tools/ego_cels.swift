// Gameplay edit from the supplied 1180x628 recording, with no rival shots.
// Keep the 480x270 ink plane and composite one shared scan raster in AIR.
import Foundation
import AVFoundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
let asset = AVURLAsset(url:URL(fileURLWithPath:args[1]))
let dir = URL(fileURLWithPath:args[2])
let reader = AVAssetImageGenerator(asset:asset)
reader.requestedTimeToleranceAfter = CMTime(value:1,timescale:60)
reader.requestedTimeToleranceBefore = .zero
func save(_ image:CGImage, _ name:String) {
    let url = dir.appendingPathComponent(name+".png") as CFURL
    let dst = CGImageDestinationCreateWithURL(url,UTType.png.identifier as CFString,1,nil)!
    CGImageDestinationAddImage(dst,image,nil)
    precondition(CGImageDestinationFinalize(dst))
}
for (i,time) in args.dropFirst(3).enumerated() {
    let t = Double(time)!
    try autoreleasepool {
        let sample = try reader.copyCGImage(at:CMTime(seconds:t,preferredTimescale:600),actualTime:nil)
        precondition(sample.width==1180 && sample.height==628)
        // Frame the head and damaged chest plate above the original attacker's arm.
        let rect = (20...26).contains(t) ? CGRect(x:150,y:0,width:880,height:495)
                                        : CGRect(x:32,y:0,width:1116,height:628)
        let graded = arcadeGrade(sample.cropping(to:rect)!)
        let plane = CGContext(data:nil,width:480,height:270,bitsPerComponent:8,bytesPerRow:1920,
            space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
        plane.interpolationQuality = .none
        plane.draw(graded,in:CGRect(x:0,y:0,width:480,height:270))
        // Unfiltered RGB compresses better than predictive filters on dither.
        let v = plane.data!.assumingMemoryBound(to:UInt8.self)
        var bytes = [UInt8]()
        for j in 0..<270 {
            bytes.append(0)
            for i in 0..<480 {
                let k = (j*480+i)*4
                bytes.append(v[k]); bytes.append(v[k+1]); bytes.append(v[k+2])
            }
        }
        try Data(bytes).write(to:dir.appendingPathComponent(String(format:"cel-%02d.rgb",i)))
    }
}
let mask = CGContext(data:nil,width:1440,height:810,bitsPerComponent:8,bytesPerRow:5760,
    space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
mask.setFillColor(red:0,green:0,blue:0,alpha:0.14)
for y in stride(from:0,to:810,by:3) {mask.fill(CGRect(x:0,y:y,width:1440,height:1))}
save(mask.makeImage()!,"raster")
