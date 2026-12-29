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
    400: [0x160A23, 0x310E3D, 0x551051, 0x882378, 0xCB589D]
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

// Anatomical registration for the 22 existing poses, independent of damage tier.
// Each row marks the outer/inner canthus, far lid and corner of the mouth.
// Coordinates are local to the face sample, with the original ink as a border.
let gaze: [(Int,Int,Int,Int,Int,Int,Int,Int)] = [
 (14,18,27,26,36,22,21,35), (14,18,29,25,37,21,22,34),
 (14,17,27,25,36,20,22,33), (14,18,28,26,36,22,0,0),
 (13,19,27,27,36,22,19,35), (14,17,28,25,37,21,20,34),
 (14,16,27,24,34,21,0,0), (15,18,28,23,36,18,23,32),
 (12,18,26,24,36,19,18,34), (0,0,0,0,0,0,0,0),
 (15,16,28,23,36,19,22,32), (13,18,25,26,34,22,18,35),
 (16,14,28,18,36,14,0,0), (13,19,26,26,35,22,0,0),
 (14,14,28,20,36,16,0,0), (14,18,26,26,36,21,0,0),
 (12,16,25,22,33,18,19,30), (11,19,24,26,32,23,0,0),
 (15,12,29,16,36,12,0,0), (13,17,26,24,34,20,0,0),
 (12,16,25,23,31,20,18,29), (13,17,26,24,34,20,0,0)
]

// Top centre, waist centre, shoulder width, upper and lower limits.
let trunks: [(Int,Int,Int,Int,Int)] = [
 (84,76,60,74,132),(78,76,59,75,134),(66,64,57,76,134),
 (67,64,57,70,128),(84,75,61,70,133),(82,78,61,73,134),
 (116,92,59,68,129),(60,83,61,72,124),(75,71,59,71,129),
 (70,84,59,55,111),(70,73,54,76,130),(111,92,57,65,119),
 (68,74,56,73,126),(76,76,59,77,130),(81,75,56,77,132),
 (75,72,55,76,127),(50,50,49,69,118),(105,89,54,71,117),
 (108,107,54,57,108),(73,75,56,68,125),(63,64,49,63,115),
 (75,73,56,69,121)
]
// Reuse the revealed costume as a texture under the character's limbs.
let suitSheet = CGImageSourceCreateWithURL(URL(fileURLWithPath:CommandLine.arguments[2]) as CFURL,nil)!
let reveal = CGImageSourceCreateImageAtIndex(suitSheet,0,nil)!
let chest = reveal.cropping(to:CGRect(x:1184,y:173,width:174,height:193))!
let cloth = CGContext(data:nil,width:64,height:64,bitsPerComponent:8,bytesPerRow:256,
                      space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
cloth.interpolationQuality = .high
cloth.draw(chest,in:CGRect(x:0,y:0,width:64,height:64))
let texels = cloth.data!.assumingMemoryBound(to:UInt8.self)
func ego(_ c:CGContext,_ pose:Int,_ tier:Int) {
    let (fx,fy,_,_,_,_) = skin[pose]
    let (a,b,h,i,e,f,m,n) = gaze[pose]
    let ink=0x2C101F, shadow=0x984735, flesh=0xF3AE89, hi=0xFFDCB2
    func fill(_ col:Int,_ v:[Int]) {
        c.setFillColor(red:CGFloat(col>>16)/255,green:CGFloat((col>>8)&255)/255,blue:CGFloat(col&255)/255,alpha:1)
        c.beginPath()
        for k in stride(from:0,to:v.count,by:2) {
            let point=CGPoint(x:v[k],y:v[k+1])
            if k==0 {c.move(to:point)} else {c.addLine(to:point)}
        }
        c.closePath();c.fillPath()
    }
    let (top,bottom,width,start,end)=trunks[pose]
    let pixels = c.data!.assumingMemoryBound(to:UInt8.self)
    c.saveGState()
    c.translateBy(x:0,y:CGFloat(c.height));c.scaleBy(x:1,y:-1)
    // Preserve the source silhouette, bare arms and crossing gloves. Attach
    // the shredded navy sash and chest shadow planes to the rib cage.
    for y in start..<end+2 {
        let t = Double(y-start)/Double(end-start)
        let center = Double(top)+Double(bottom-top)*t
        for x in max(0,Int(center)-width/2-3)..<min(c.width,Int(center)+width/2+3) {
            let u = Int((Double(x)-center)*60/Double(width))+30
            let v = Int(60*t)
            let j = (y*c.width+x)*4
            let r=Int(pixels[j]),g=Int(pixels[j+1]),bl=Int(pixels[j+2])
            if pixels[j+3]<235 {continue}
            // The base poses have three kinds of occlusion: glove, bare
            // forearm, and the lowered chin. Preserve each in front of the suit.
            if pose==1 && x<59 && y<118 || pose==5 && x<68 && y<120 ||
               pose==6 && x<90 && y<116 || pose==7 && x<45 && y<115 {continue}
            if pose==3 && y<118 && x<78 && x>48 ||
               pose==8 && y<121 && x>54 && x<105 && y>90-(x-67)/2 ||
               pose==13 && y<109 && y>81 || pose==17 && (x<78 || x>108 || y>108) ||
               pose==19 && y<101 && y>76 {continue}
            let underJaw = x >= fx-10 && x <= fx+26 && y <= fy+37
            if x < fx-10 && u<14 && r>g+22 && bl<124 {continue}
            let gold = r-g<66 && g-bl>26 && r>g && g>80
            if underJaw {continue}
            if u < -1 || u>60 || (v>44 && (u<4 || u>56)) {continue}
            if u<12 || u>46 || v<16 || pose==17 || pose==3 {
                if (r-bl>32 && r-g>32 || r>g+15 && bl<121 && !gold) {continue}
                if min(r,g,bl)<26 && r<86 {continue}
            }
            if !gold && bl>g+23 && v>45 {continue}
            if v>30 && (u<6 || u>54) && r-bl>36 && !gold {continue}
            if pose==11 && x>117 && v<18 {continue}
            let tx = min(62,max(2,u+2))
            let ty = min(63,max(0,v))
            let tIndex = (ty*64+tx)*4
            var col = Int(texels[tIndex])<<16 | Int(texels[tIndex+1])<<8 | Int(texels[tIndex+2])
            if v>55 || (v>42 && u<6) {col = (u+v)%13<3 ? 0x353366 : 0x1C1A4A}
            if v<13 && u<16 {col = v<7 ? 0xF4B78F : 0xD88868}
            if v<14 && u>45 {col = 0x232355}
            if tier>0 && (u+v==42 || u+v==46) && u>14 && u<24 {col=0x8D3734}
            if tier>1 && v+u/2==46 && u>10 && u<21 {col=0x8D3734}
            pixels[j]=UInt8(col>>16);pixels[j+1]=UInt8((col>>8)&255);pixels[j+2]=UInt8(col&255)
        }
    }
    // Forward thigh (hip to knee), in unscaled cel coordinates. Follow
    // the extended leg in the kick and the folded leg in flight.
    let quad: [(Int,Int,Int,Int)] = [
        (89,146,122,164), (86,149,118,173), (60,148,79,180),
        (64,137,103,133), (88,148,128,165), (90,148,124,170),
        (109,145,140,163), (99,127,150,107), (85,149,119,168),
        (106,116,136,139), (69,143,116,139), (77,127,109,152),
        (86,140,113,161), (90,148,126,167), (91,154,122,174),
        (86,148,120,169), (62,135,68,171), (107,152,144,172),
        (124,131,138,169), (88,143,121,164), (79,131,83,171),
        (86,142,117,166)
    ]
    let (qx,qy,kx,ky) = quad[pose]
    let dx = Double(kx-qx), dy = Double(ky-qy)
    let len = hypot(dx,dy)
    for y in max(0,min(qy,ky)-14)..<min(c.height,max(qy,ky)+14) {
        for x in max(0,min(qx,kx)-14)..<min(c.width,max(qx,kx)+14) {
            let j = (y*c.width+x)*4
            guard pixels[j+3] > 239, Int(pixels[j+2]) > Int(pixels[j])+19 else {continue}
            let u = Int((Double(x-qx)*dx + Double(y-qy)*dy)/len)
            let v = Int((Double(y-qy)*dx - Double(x-qx)*dy)/len)
            let fray = [2,4,1,0,2,3,8,5,3,0,2,5,3,2,1,6,4,0,2,1,7,2,3,1]
            let start = fray[max(0,min(23,v+11))]+2-tier
            let end = Int(len)+6-fray[max(0,min(23,10-v))]/2
            let edge = 13 - max(0,u-16)/5 - max(0,11-u)/3
            if u<start || u>=end || abs(v)>edge {continue}
            var col = flesh
            let bulge = (u-15)*(u-15)/70
            if v < -3 && v > -11 + bulge {col = hi}
            if v < -9 && v <= -11 + bulge {col = 0xE2956E}
            if v > 3 || u < start+4 {col = 0xDD8962}
            if v > 6 || u>end-3 || u<start+2 {col = shadow}
            if v == 4-bulge && u>13 && u<Int(len)-6 {col = 0x9A513B}
            if v == 5-bulge && u>17 && u<Int(len)-6 {col = hi}
            if u>Int(len)-10 && v>1 && v<5 {col = 0xBD6748}
            if u>Int(len)-8 && v < -2 && v > -6 {col = hi}
            if u == Int(len)-5+v/3 && v > -4 {col = 0xA55440}
            if u==start || u==end-1 || abs(v)==edge {col = ink}
            if u<start+6 && (v == -6 || v == 1) {col = 0x262555}
            pixels[j]=UInt8(col>>16);pixels[j+1]=UInt8((col>>8)&255);pixels[j+2]=UInt8(col&255)
        }
    }
    c.translateBy(x:CGFloat(fx-16),y:CGFloat(fy-5))
    if pose != 9 {
        // Skin-coloured brow ridge and a sharp, low upper lid. No gold brow.
        fill(flesh,[a-1,b-4,a+5,b-4,h,i-3,e,f-3,e,f,h,i+1,a,b+1])
        fill(shadow,[a-1,b-2,a+2,b-3,h,i-1,h+1,i-4,h+2,i,h,i+2,a,b+1])
        fill(hi,[a,b-2,a+2,b-3,h-2,i-2,a+5,b+1])
        fill(ink,[a-1,b-1,h,i-1,h+1,i+1,a+6,i+1,a+1,b+4])
        fill(0xFFF8EB,[a+1,b+1,h-2,i,a+6,i,a+2,b+4])
        fill(0x73008A,[h-7,i-3,h-4,i-1,h-5,i,h-7,i])
        fill(ink,[h-6,i-3,h-5,i-2,h-5,i,h-6,i])
        fill(ink,[h,i,e,f-1,e-1,i+1,h+1,i+2])
        fill(0xFFFAE9,[h+2,i,e-1,f+1,e-2,i+1])
        fill(0x80098A,[h+3,i,h+5,i-1,h+4,i+1])
        fill(shadow,[a+1,i+2,a+8,i+2,a+3,i+3,a-1,i+5])
        if m>0 {
            fill(ink,[m-3,n-2,m,n,m+6,n+1,m+8,n,m+6,n+3,m+1,n+3,m-2,n+1])
            fill(0xFFF5D9,[m-1,n,m+2,n+1,m+6,n+1,m+5,n+2,m+1,n+2])
        }
        let ear = a-9
        fill(ink,[ear-2,i,ear+1,i,ear+2,i+3,ear,i+5,ear-2,i+3])
        fill(0xFFB418,[ear-1,i,ear+1,i+1,ear+1,i+3,ear-1,i+4])
        fill(0xFFF798,[ear-1,i+1,ear,i+1,ear,i+3,ear-1,i+3])
    }
    c.restoreGState()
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
    if form == 400 {
        let group = Int(fields[0])!
        ego(c,pose,group >= 1500 ? 2 : group >= 1000 ? 1 : 0)
    }
    let output = folder.appendingPathComponent(stem+".cel")
    let file = CGImageDestinationCreateWithURL(output as CFURL,UTType.png.identifier as CFString,1,nil)!
    CGImageDestinationAddImage(file,c.makeImage()!,nil)
    precondition(CGImageDestinationFinalize(file))
}
