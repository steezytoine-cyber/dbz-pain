// Build form palettes from the corresponding gold pose. The lower edge follows
// the ear, temples and widow's peak in sprite coordinates, independent of hues.
// No screen-space or height-based tinting. All points are in the unscaled cel.
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let outlines: [[Int]] = [
    [48,0,124,0,124,47,114,54,108,45,102,56,96,46,90,42,86,42,81,49,79,59,75,56,72,59,72,67,74,71,61,69],
    [38,0,110,0,110,47,102,55,98,45,92,55,87,46,82,42,76,42,71,48,70,59,65,56,62,59,62,66,63,70,47,65],
    [30,0,104,0,104,46,94,54,89,44,85,54,80,47,73,42,69,42,64,48,62,59,57,56,54,59,54,66,56,70,37,66],
    [22,0,102,0,102,48,95,55,90,46,85,57,79,48,73,43,69,43,64,50,62,60,57,57,54,60,54,67,35,66],
    [56,0,133,0,133,44,126,56,122,47,117,58,111,48,106,44,102,44,96,50,94,60,89,57,86,61,86,68,65,66],
    [40,0,120,0,120,43,112,54,108,45,103,56,98,47,91,42,87,42,81,48,80,58,75,56,72,59,72,67,47,65],
    [84,0,157,0,157,43,151,52,147,46,144,56,139,45,134,42,130,42,124,47,121,57,116,54,113,57,113,65,89,64],
    [0,0,80,0,80,41,74,47,68,38,64,49,58,42,50,38,46,38,43,46,43,55,39,53,36,56,37,69,14,69],
    [45,0,114,0,114,44,105,54,101,44,95,56,90,46,84,42,79,42,73,48,72,59,67,56,64,59,64,68,53,65],
    [1,0,78,0,78,36,66,47,65,35,61,29,56,33,52,25,47,22,41,22,37,26,34,34,29,31,27,38,28,45,34,53,19,52,1,42],
    [31,0,100,0,100,44,91,54,88,43,84,53,78,44,72,40,67,40,62,46,61,57,56,54,54,59,54,66,42,65],
    [90,0,164,0,164,44,158,55,154,46,150,57,145,47,139,43,136,43,129,50,128,59,123,56,119,60,119,66,99,65],
    [25,0,90,0,90,40,86,43,80,37,78,42,71,36,64,35,60,36,55,43,55,51,50,53,49,60,55,69,34,67],
    [39,0,119,0,119,44,106,53,102,46,97,56,92,47,87,43,81,43,75,51,75,60,70,57,66,62,66,70,45,67],
    [42,0,103,0,103,45,97,48,92,38,90,44,83,39,78,36,74,36,70,41,69,51,65,49,61,51,58,55,58,64,62,68,40,62,40,0],
    // Both raised gloves overlap the hair in the overhead windup.
    [44,50,55,32,64,22,70,18,84,22,94,25,99,36,100,50,98,55,94,44,88,54,83,45,76,41,72,41,67,47,66,57,61,55,58,60,58,64,50,62],
    [18,0,78,0,78,41,71,44,68,37,64,45,59,38,54,35,50,35,46,41,44,49,40,46,37,50,37,58,21,53],
    [67,0,140,0,140,49,129,55,127,46,121,58,115,48,109,44,105,44,100,50,98,59,92,57,89,60,89,69,75,66],
    [49,0,127,0,127,26,121,30,113,22,112,28,105,22,99,22,94,27,93,34,87,37,86,43,92,52,59,51],
    [38,0,114,0,114,44,106,50,104,43,99,53,93,44,87,40,84,40,79,46,77,55,72,53,70,55,70,64,42,64],
    [25,0,91,0,91,35,85,42,80,36,76,44,71,37,67,34,63,34,58,39,56,48,51,46,50,51,51,58,29,56],
    [40,0,113,0,113,44,104,50,101,42,96,52,91,43,85,39,82,39,76,45,75,54,70,52,67,56,67,62,42,60]
]

// Independent safety samples. Each tuple is a forehead point and a
// rectangle over the eyes, nose and cheeks. A moved fringe must not touch them.
let skin: [(Int,Int,Int,Int,Int,Int)] = [
    (89,49,84,60,106,75), (78,49,73,59,94,74), (71,49,66,59,87,74),
    (70,50,65,60,86,73), (103,49,98,60,118,75), (90,49,84,60,103,74),
    (131,49,125,60,144,73), (52,44,46,54,69,66), (83,49,77,60,96,75),
    (44,29,36,36,54,53), (70,48,63,58,85,74), (138,48,131,60,150,75),
    (64,41,58,49,80,63), (84,49,78,60,100,74), (76,42,71,49,90,65),
    (75,47,70,59,94,72), (53,41,48,48,65,60), (109,50,101,60,121,73),
    (100,27,96,32,115,46), (86,46,80,55,99,68), (66,39,60,47,78,60),
    (84,45,78,55,97,68)
]
let ramps = [
    0:   [0x100D19, 0x1B1421, 0x211927, 0x302436, 0x433549],
    200: [0x38122B, 0x901532, 0xEA1D3A, 0xFF4B51, 0xFF9680],
    300: [0x101737, 0x054887, 0x0477B0, 0x0BCBF1, 0x96FFFF],
    400: [0x1A0B34, 0x511285, 0x8F1FD4, 0xC735FE, 0xF5A9FF]
]

func color(_ luma: Double, ramp: [Int]) -> (UInt8,UInt8,UInt8) {
    let t = min(3.999, max(0, (luma - 34) / 54))
    let i = Int(t)
    func channel(_ shift: Int) -> UInt8 {
        let a = Double((ramp[i] >> shift) & 255), b = Double((ramp[i+1] >> shift) & 255)
        return UInt8(a + (b-a)*(t-Double(i)))
    }
    return (channel(16), channel(8), channel(0))
}

let folder = URL(fileURLWithPath: CommandLine.arguments[1])
let space = CGColorSpaceCreateDeviceRGB()
let format = CGImageAlphaInfo.premultipliedLast.rawValue
for url in try FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil)
        where url.pathExtension == "png" {
    let stem = url.deletingPathExtension().lastPathComponent
    let fields = stem.split(separator:"-")
    let pose = Int(fields.last!)!
    let form = Int(fields[fields.count-2])!
    let base = CGImageSourceCreateImageAtIndex(CGImageSourceCreateWithURL(url as CFURL,nil)!,0,nil)!
    let w = base.width, h = base.height
    let c = CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:space,bitmapInfo:format)!
    c.draw(base,in:CGRect(x:0,y:0,width:w,height:h))
    let pixels = c.data!.assumingMemoryBound(to:UInt8.self)
    let poly = outlines[pose]
    let path = CGMutablePath()
    path.move(to:CGPoint(x:poly[0],y:poly[1]))
    for k in stride(from:2,to:poly.count,by:2) {
        path.addLine(to:CGPoint(x:poly[k],y:poly[k+1]))
    }
    path.closeSubpath()
    let grid = (0..<256).map { color(Double($0),ramp:ramps[form]!) }
    let (fx, fy, x1, y1, x2, y2) = skin[pose]
    var tinted = 0
    for y in 0..<min(h, Int(path.boundingBox.maxY)) {
        for x in 0..<w {
            let k = (y*w+x)*4
            let a = Int(pixels[k+3])
            if a == 0 || !path.contains(CGPoint(x:Double(x)+0.5,y:Double(y)+0.5)) { continue }
            let forehead = abs(x-fx) <= 2 && abs(y-fy) <= 2
            let face = (x1...x2).contains(x) && (y1...y2).contains(y)
            precondition(!forehead && !face, "Hair boundary reaches skin on pose \(pose) at \(x),\(y)")
            let r = Int(pixels[k]), g = Int(pixels[k+1]), b = Int(pixels[k+2])
            let luma = (54*r+183*g+19*b)*255/(256*a)
            if luma < 36 { continue }
            let (red,green,blue) = grid[luma]
            pixels[k] = UInt8(Int(red)*a/255)
            pixels[k+1] = UInt8(Int(green)*a/255)
            pixels[k+2] = UInt8(Int(blue)*a/255)
            tinted += 1
        }
    }
    precondition(tinted > 400, "Empty hair region for \(stem)")
    let output = folder.appendingPathComponent(stem+".cel")
    let file = CGImageDestinationCreateWithURL(output as CFURL,UTType.png.identifier as CFString,1,nil)!
    CGImageDestinationAddImage(file,c.makeImage()!,nil)
    precondition(CGImageDestinationFinalize(file))
}
