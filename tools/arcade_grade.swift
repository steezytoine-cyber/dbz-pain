import Foundation
import CoreGraphics

// Shared art direction for full-screen fighter cels. Quantize in virtual
// screen space, then triple the texels so bilinear sampling in IKEMEN
// keeps the stepped outline even during an animated camera push.
func arcadeGrade(_ image:CGImage) -> CGImage {
    let space = CGColorSpaceCreateDeviceRGB()
    let w = 480, h = 270, scale = 3
    let c = CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,
                      space:space,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
    c.interpolationQuality = .high
    c.draw(image,in:CGRect(x:0,y:0,width:w,height:h))
    let pixels = c.data!.assumingMemoryBound(to:UInt8.self)
    let out = CGContext(data:nil,width:w*scale,height:h*scale,bitsPerComponent:8,bytesPerRow:w*scale*4,
                        space:space,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
    let dst = out.data!.assumingMemoryBound(to:UInt8.self)
    let bayer = [0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5]
    let ink = [7,5,24], paper = [255,247,218]
    var printSeed:UInt32 = 915
    for y in 0..<h {
        for x in 0..<w {
            let src = 4*(y*w+x)
            let luma = (Int(pixels[src])*3 + Int(pixels[src+1])*6 + Int(pixels[src+2]))/10
            let mid = max(0,1-abs(Double(luma)-130)/123)
            printSeed = printSeed &* 1664525 &+ 1013904223
            let grain = Double(printSeed)/4294967296
            let dot = ((x+2*(y/3))%4 == 0 && y%3 == 0)
            let screen = dot ? 0.41*mid : 0
            let dither = Double(bayer[(y%4)*4+x%4]-8)*1.26
            // Two irregular dry-brush corners, without crossing the eye line.
            let u = y < h/2 ? x : w-1-x
            let v = min(y,h-1-y)
            let edge = Double(v)+Double(u)*0.078
            let slash = sin(Double(v)*2.8+Double(u)*0.34)
            let scrape = edge < 13+slash*4+grain*3
            let grit = grain < 0.014 && mid > 0.24
            var rgb = [Int](repeating:0,count:3)
            for k in 0..<3 {
                let input = Double(pixels[src+k])
                let tone = (input-116)*1.105 + 116 + dither + (grain-0.5)*8
                let step = min(15,max(0,Int((tone/17).rounded())))
                let value = Double(step*17)
                let a = luma < 33 || scrape ? 1 : grit ? 0.68 : screen
                let result = value*(1-a) + Double(ink[k])*a
                rgb[k] = scrape && grain > 0.965 ? paper[k] : max(ink[k],Int(result))
            }
            for row in 0..<scale {
                let shade = row == 2 ? 0.86 : 1
                for col in 0..<scale {
                    let at = ((y*scale+row)*w*scale+x*scale+col)*4
                    for k in 0..<3 {dst[at+k] = UInt8(Double(rgb[k])*shade)}
                    dst[at+3] = 255
                }
            }
        }
    }
    return out.makeImage()!
}
