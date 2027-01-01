// Draw the cuts from existing fighter art. Only pre-render the printed layers.
// The camera, electricity and impact cuts run in IKEMEN.
import Foundation
import CoreGraphics
import CoreText
import ImageIO
import UniformTypeIdentifiers

let folder = URL(fileURLWithPath:CommandLine.arguments[1])
let w = 640, h = 360
let rgb = CGColorSpaceCreateDeviceRGB()
func board() -> CGContext {
    CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,
              space:rgb,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
}
func url(_ n:String) -> CFURL { folder.appendingPathComponent(n+".png") as CFURL }
func save(_ c:CGContext,_ index:Int) {
    let file = CGImageDestinationCreateWithURL(url("royal-\(index)"),UTType.png.identifier as CFString,1,nil)!
    let raw = c.makeImage()!
    CGImageDestinationAddImage(file,arcadeGrade(raw),nil)
    precondition(CGImageDestinationFinalize(file))
}
func printCel(_ name:String,_ rect:CGRect,_ tint:Int) -> CGImage {
    let original = CGImageSourceCreateImageAtIndex(CGImageSourceCreateWithURL(url(name),nil)!,0,nil)!
    let c = board()
    c.interpolationQuality = .high
    c.draw(original.cropping(to:rect)!,in:CGRect(x:0,y:0,width:w,height:h))
    let pixels = c.data!.assumingMemoryBound(to:UInt8.self)
    for y in 0..<h {
        for x in 0..<w {
            let i = 4*(w*y+x)
            let luma = (3*Int(pixels[i])+5*Int(pixels[i+1])+2*Int(pixels[i+2]))/10
            let a = (x+y)%6-3, b = (x-y+6*h)%6-3
            let dot = a*a+b*b
            let value = luma < 35 ? 10 : luma > 201 ? 252 : (dot < (196-luma)/12 ? 16 : 236)
            let v = UInt8(value)
            if tint == 1 {
                pixels[i] = v
                pixels[i+1] = UInt8(value*78/100)
                pixels[i+2] = UInt8(value/4)
            } else {
                pixels[i] = v
                pixels[i+1] = UInt8(value*98/100)
                pixels[i+2] = UInt8(clamping:value < 100 ? value+8 : value-14)
            }
        }
    }
    return c.makeImage()!
}
let full = CGRect(x:0,y:0,width:w,height:h)
let fist = printCel("first",CGRect(x:32,y:349,width:656,height:369),1)
let eye = printCel("eye",CGRect(x:648,y:139,width:752,height:423),1)
for (i,art) in [fist,eye].enumerated() {
    let c = board()
    c.draw(art,in:full)
    save(c,i)
}

// Dedicated Cell-era uniform for the body shot. Keep the live armor untouched.
let actorURL = URL(fileURLWithPath:CommandLine.arguments[2]) as CFURL
let sheet = CGImageSourceCreateImageAtIndex(CGImageSourceCreateWithURL(actorURL,nil)!,0,nil)!
let side = sheet.width/2
for i in 0..<4 {
    let c = CGContext(data:nil,width:240,height:240,bitsPerComponent:8,bytesPerRow:960,
                    space:rgb,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
    let rect = CGRect(x:side*(i%2),y:side*(i/2),width:side,height:side)
    c.interpolationQuality = .high
    c.draw(sheet.cropping(to:rect)!,in:CGRect(x:0,y:0,width:240,height:240))
    let file = CGImageDestinationCreateWithURL(url("actor-\(i)"),UTType.png.identifier as CFString,1,nil)!
    CGImageDestinationAddImage(file,c.makeImage()!,nil)
    precondition(CGImageDestinationFinalize(file))
}
