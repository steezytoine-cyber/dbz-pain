// Native 100px Scouter face slot. Sample the actual form's neutral cel as one
// rigid image so the eyes and hairline keep their original pixel alignment.
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
let source = CGImageSourceCreateWithURL(URL(fileURLWithPath:args[1]) as CFURL,nil)!
let cel = CGImageSourceCreateImageAtIndex(source,0,nil)!
let vegeta = args[3] == "vegeta"
let second = args[4] == "2"
let c = CGContext(data:nil, width:100, height:100, bitsPerComponent:8, bytesPerRow:400,
                  space:CGColorSpaceCreateDeviceRGB(), bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
let scale: CGFloat = vegeta ? 1.06 : (second ? 1.08 : 1.12)
let center: CGFloat = vegeta ? 87 : 89
let height = CGFloat(cel.height)*scale
c.interpolationQuality = .none
c.draw(cel, in:CGRect(x:50-center*scale, y:100-height+(vegeta ? 7 : 4),
                      width:CGFloat(cel.width)*scale, height:height))
// Frame SSJ2 with two small electrical accents outside the face. Vegeta's
// two golden forms share the same body art in the supplied archive.
if second {
    c.setShouldAntialias(false)
    for points in [[(1,45),(10,59),(5,59),(17,78)],[(99,90),(90,75),(96,77),(86,60)]] {
        for width in [3,1] {
            c.setLineWidth(CGFloat(width))
            c.setStrokeColor(red:width == 3 ? 0.17 : 0.94, green:width == 3 ? 0.67 : 1, blue:1, alpha:1)
            c.addLines(between:points.map { CGPoint(x:$0.0,y:$0.1) })
            c.strokePath()
        }
    }
}
// Ultra Ego's lowered brow and gold hoop need more than a few texels.
if vegeta && args[4] == "5" {
    let url = URL(fileURLWithPath:args[5])
    let sheet = CGImageSourceCreateImageAtIndex(CGImageSourceCreateWithURL(url as CFURL,nil)!,0,nil)!
    let face = sheet.cropping(to:CGRect(x:190,y:4,width:461,height:461))!
    c.interpolationQuality = .high
    c.draw(face,in:CGRect(x:0,y:0,width:100,height:100))
}
let output = CGImageDestinationCreateWithURL(URL(fileURLWithPath:args[2]) as CFURL, UTType.png.identifier as CFString,1,nil)!
CGImageDestinationAddImage(output,c.makeImage()!,nil)
precondition(CGImageDestinationFinalize(output))
