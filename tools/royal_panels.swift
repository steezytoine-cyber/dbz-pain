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
    // Text stays transparent and is composited after the printed page.
    CGImageDestinationAddImage(file,index == 6 ? raw : arcadeGrade(raw),nil)
    precondition(CGImageDestinationFinalize(file))
}
let ink = CGColor(red:0.045,green:0.026,blue:0.071,alpha:1)
let paper = CGColor(red:1,green:0.983,blue:0.93,alpha:1)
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
let blue = printCel("before",CGRect(x:536,y:178,width:880,height:495),0)
let grin = printCel("grin",CGRect(x:0,y:0,width:1440,height:810),0)
let rise = printCel("rise",CGRect(x:80,y:0,width:1280,height:720),0)
let fist = printCel("first",CGRect(x:32,y:349,width:656,height:369),1)
let eye = printCel("eye",CGRect(x:648,y:139,width:752,height:423),1)
for (i,art) in [fist,eye,blue,grin,rise].enumerated() {
    let c = board()
    c.draw(art,in:full)
    save(c,i)
}
// Diagonal two-panel spread, followed by a bubble on its own screen layer.
let page = board()
page.draw(grin,in:CGRect(x:61,y:0,width:w,height:h))
page.saveGState()
page.move(to:CGPoint(x:0,y:0)); page.addLine(to:CGPoint(x:197,y:0))
page.addLine(to:CGPoint(x:329,y:h)); page.addLine(to:CGPoint(x:0,y:h))
page.closePath(); page.clip()
page.draw(rise,in:CGRect(x:-152,y:0,width:w,height:h))
page.restoreGState()
for (width,color) in [(15.0,ink),(8.0,paper)] {
    page.move(to:CGPoint(x:197,y:0)); page.addLine(to:CGPoint(x:329,y:h))
    page.setStrokeColor(color); page.setLineWidth(width); page.strokePath()
}
save(page,5)
let balloon = board()
let oval = CGRect(x:33,y:153,width:178,height:178)
balloon.setLineWidth(6)
balloon.setStrokeColor(ink); balloon.setFillColor(paper)
balloon.strokeEllipse(in:oval); balloon.fillEllipse(in:oval)
balloon.move(to:CGPoint(x:185,y:206)); balloon.addLine(to:CGPoint(x:300,y:158))
balloon.addLine(to:CGPoint(x:198,y:239))
balloon.drawPath(using:.fillStroke)
balloon.fillEllipse(in:oval)
let font = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString,28,nil)
for (k,s) in ["GO ON.","HIT ME","HARDER."].enumerated() {
    let line = CTLineCreateWithAttributedString(NSAttributedString(string:s,attributes:[
        NSAttributedString.Key(kCTFontAttributeName as String):font,
        NSAttributedString.Key(kCTForegroundColorAttributeName as String):ink]))
    let width = CTLineGetTypographicBounds(line,nil,nil,nil)
    balloon.textPosition = CGPoint(x:122-width/2,y:Double(263-k*31))
    CTLineDraw(line,balloon)
}
save(balloon,6)
