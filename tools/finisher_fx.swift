// Original 480x270 pixel effects. The game layers its form-specific attack
// cels between the moving sky and the plasma in screen coordinates.
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let dir = URL(fileURLWithPath: CommandLine.arguments[1])
let space = CGColorSpaceCreateDeviceRGB()
let white = 0xfffef8
let night = 0x060520
typealias P = (Double,Double)
var seed:UInt32 = 0
func rnd(_ n:Double) -> Double {
    seed = seed &* 1664525 &+ 1013904223
    return Double(seed) / 4294967296 * n
}
func render(_ name:String, _ draw:(CGContext)->Void) {
    let c = CGContext(data:nil,width:480,height:270,bitsPerComponent:8,bytesPerRow:1920,
                      space:space, bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
    c.translateBy(x:0,y:270)
    c.scaleBy(x:1,y:-1)
    c.setShouldAntialias(false)
    draw(c)
    let url = dir.appendingPathComponent(name+".png")
    let out = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString,1,nil)!
    CGImageDestinationAddImage(out,c.makeImage()!,nil)
    precondition(CGImageDestinationFinalize(out))
}
extension CGContext {
    func ink(_ v:Int,_ a:Double=1) {
        let r = Double(v >> 16)/255, g = Double((v >> 8)&255)/255, b = Double(v&255)/255
        setFillColor(red:r,green:g,blue:b,alpha:a)
        setStrokeColor(red:r,green:g,blue:b,alpha:a)
    }
    func fillAll(_ v:Int,_ a:Double=1) {
        ink(v,a); fill(CGRect(x:0,y:0,width:480,height:270))
    }
    func disc(_ x:Double,_ y:Double,_ r:Double,_ h:Double) {
        fillEllipse(in:CGRect(x:x-r,y:y-h,width:r*2,height:h*2))
    }
    func ring(_ x:Double,_ y:Double,_ r:Double,_ h:Double,_ w:Double) {
        setLineWidth(w)
        strokeEllipse(in:CGRect(x:x-r,y:y-h,width:r*2,height:h*2))
    }
    func glow(_ x:Double,_ y:Double,_ r:Double,_ v:Int,_ a:Double=1) {
        for i in (1...14).reversed() {
            let rad = r*Double(i)/14
            ink(v,0.116*a); disc(x,y,rad,rad)
        }
    }
    func line(_ a:P,_ b:P,_ w:Double) {
        setLineWidth(w); move(to:CGPoint(x:a.0,y:a.1))
        addLine(to:CGPoint(x:b.0,y:b.1)); strokePath()
    }
    func poly(_ ps:[P]) {
        beginPath()
        for (i,p) in ps.enumerated() {
            let v = CGPoint(x:p.0,y:p.1)
            if i == 0 { move(to:v) } else { addLine(to:v) }
        }
        closePath(); fillPath()
    }
    func rays(_ x:Double,_ y:Double,_ r:Double,_ reach:Double,_ count:Int,_ w:Double) {
        for _ in 0..<count {
            let t = rnd(6.283), u = cos(t), v = sin(t)
            let a = r+rnd(45), b = a+8+rnd(reach), d = rnd(w)+0.35
            poly([(x+u*a,y+v*a),(x+u*b-v*d,y+v*b+u*d),(x+u*b+v*d,y+v*b-u*d)])
        }
    }
    func fork(_ from:P,_ to:P,_ color:Int,_ width:Double) {
        var ps = [from]
        for i in 1..<13 {
            let k = Double(i)/13
            ps.append((from.0+(to.0-from.0)*k+rnd(23)-11,from.1+(to.1-from.1)*k+rnd(24)-12))
        }
        ps.append(to)
        for (v,w) in [(color,width*3),(white,width)] {
            ink(v)
            for (a,b) in zip(ps,ps.dropFirst()) { line(a,b,w) }
        }
    }
}

// A curved planetary limb with three scales of cloud cover and a thin atmosphere.
func orbit(_ c:CGContext,_ t:Double) {
    seed = 26
    c.fillAll(0x050419)
    c.glow(360,55,240,0x39237a,0.46)
    for _ in 0..<320 {
        let x=rnd(480),y=rnd(270)
        c.ink(0x99cbff,0.25+rnd(0.75)); c.disc(x,y,0.65,0.65)
        if rnd(1)>0.97 {c.line((x-3,y),(x+3,y),1); c.line((x,y-3),(x,y+3),1)}
    }
    let x=84.0-t*22, y=340.0+t*42, r=264.0
    for (d,col) in [(18.0,0x151443),(9.0,0x252381),(5.0,0x295ede),(2.0,0x4cbaff),(0.0,0xdfffff)] {
        c.ink(col); c.disc(x,y,r+d,r+d)
    }
    for iy in 0..<270 {
        let b = (Double(iy)-y)/(r-2)
        if abs(b)>=1 {continue}
        for ix in 0..<400 {
            let a=(Double(ix)-x)/(r-2), q=1-a*a-b*b
            if q<=0 {continue}
            let z=sqrt(q), u=asin(a)*21+z*9, v=asin(b)*25
            let band = sin(u*0.48+sin(v)*0.45)+sin(v*0.77+u*0.24)+sin(z*66+u)*0.51
            let tuft=sin(v*4+u+band*2)*0.33+sin(19*u+v)*0.09
            let color = band+tuft > 1.32 ? 0x87d9ff : (band+tuft > 0.78 ? 0x3b82cc : (band < -1.2 ? 0x185283 : 0x183373))
            c.ink(z < 0.17 ? 0x59d6ff : color)
            c.fill(CGRect(x:ix,y:iy,width:1,height:1))
        }
    }
    c.ink(0x050724,0.71);c.disc(x-90,y+68,r,r)
    let p:P=(x+163,y-207)
    c.glow(p.0,p.1,64,0xff9821)
    let k = min(1,t*4.5)
    let b:P=(p.0+320*k,p.1-164*k)
    let width = max(0.4,(t-0.13)*35)
    for (w,col) in [(3.0,0x8b3e45),(2.5,0xe97929),(1.95,0xffcf31),(1.2,white)] {
        c.ink(col); c.line(p,b,w*width)
        c.disc(p.0,p.1,w*width,w*width*0.78)
    }
    c.saveGState();c.translateBy(x:p.0,y:p.1);c.rotate(by:-0.475)
    for i in 0..<4 {
        let f = t*1.45-Double(i)*0.21
        if f<0 || f>1 {continue}
        c.ink(white,1-f*0.85); c.ring(17+f*155,0,4+f*30,13+f*156,1+4*f)
        c.ink(0xffce42);c.ring(12+f*155,0,4+f*30,15+f*156,1.2)
    }
    c.restoreGState()
    c.ink(white); c.rays(p.0,p.1,8+t*31,94,24,1.8)
}

func column(_ c:CGContext,_ t:Double,_ rush:Bool,_ mid:Int,_ light:Int) {
    seed=441
    c.fillAll(rush ? 0x260c38 : 0x080e37)
    c.glow(234,155,245,mid)
    for _ in 0..<68 {
        let sign = rnd(2)<1 ? -1.0 : 1.0
        let x = 240+sign*(rnd(233)+t*69), y = rnd(152)-t*21
        let r = 8+rnd(61)
        c.ink(mid,0.58);c.disc(x,y,r,r*0.23)
        c.ink(rush ? 0x421454 : 0x141f62); c.disc(x,y-3,r,r*0.24)
    }
    for i in 0..<3 {
        c.ink([0x312961,0x1d143e,0x0e0926][i])
        for _ in 0..<35 {
            let x=rnd(490), y=140+Double(i)*20+rnd(36), w=6+rnd(44)
            c.poly([(x-w,236),(x-w*0.5,y),(x+w*0.28,y-5),(x+w,236)])
        }
    }
    c.fillAll(mid,0.09)
    if rush {
        // The close-range finish detonates outwards from the ground.
        let r=7+t*t*290
        for i in 0..<3 {
            let k=max(0,t-Double(i)*0.16)
            c.ink(white,1-k);c.ring(234,193,360*k,65*k,3)
        }
        c.ink(light); c.rays(234,192,r*0.55,255,65,8)
        c.ink(mid); c.disc(234,200,r*1.18,r*0.81)
        c.ink(light); c.disc(234,200,r*1.1,r*0.78)
        c.ink(white); c.disc(234,200,r,r*0.71)
        c.ink(0x0d042a);c.poly([(0,213),(236,202),(480,212),(480,270),(0,270)])
        for _ in 0..<90 {
            let angle = rnd(3.14), v=t*(60+rnd(270))
            let x=234+cos(angle)*v, y=210-sin(angle)*v+50*t*t
            c.ink(night);c.poly([(x-5,y),(x+4,y-7),(x+7,y+4),(x,y+8)])
        }
        for side in [-1.0,1.0] {
            c.fork((234,199),(234+side*290,265),mid,2)
            c.fork((234,192),(234+side*177,-13),light,1)
        }
        return
    }
    let width = 3+t*t*76
    let h=max(-35.0,198-t*1000)
    for (k,col) in [(1.55,mid),(1.15,light),(0.91,white)] {
        let a=width*k
        c.ink(col); c.poly([(234-a,204),(234-a*0.78,h),(234+a*0.78,h),(234+a,204)])
        c.disc(234,198,a*2.5,a*1.02)
    }
    for i in 0..<5 {
        let f = t*1.85-Double(i)*0.23
        if f<=0 || f>1 {continue}
        let y = 195-f*202
        c.ink(light);c.ring(234,y,width+f*146,f*28+3,5)
        c.ink(white);c.ring(234,y-1,width+f*146,f*28+3,2)
    }
    c.ink(white);c.rays(234,198,width,180,56,2)
    c.ink(0x090522)
    for j in 0..<32 {
        let x=Double(j)*17-20, y=220-abs(x-240)*0.23+rnd(35)
        c.poly([(x-11,275),(x,y),(x+26,y-10),(x+48,275)])
    }
    for i in 0..<47 {
        let a=rnd(3.14), k = t*(90+rnd(228)), s=1+rnd(6)
        let x=234+cos(a)*k, y=213-sin(a)*k+46*t*t
        c.ink(i%3==0 ? light : night)
        c.poly([(x-s,y),(x,y-s*2),(x+s,y+s),(x,y+s*1.3)])
    }
}

for (kind,base,mid,light) in [("g",0x060f3f,0x1653c0,0x4ceeff),
                               ("v",0x220c34,0xc94021,0xffd623),
                               ("r",0x140821,0x891aba,0xf796fc)] {
    let gold = kind=="v", rush = kind=="r"
    for i in 0..<13 {
        seed=UInt32(8499+i)
        let t=Double(i)/12
        render("\(kind)-rear-\(i)") { c in
            c.fillAll(base); c.glow(272,138,250,mid)
            c.ink(light,0.55); c.rays(270,146,34,356,85,4)
            c.ink(white); c.rays(270,146,77,350,39,1.5)
            if gold || rush {
                c.fork((92,-15),(185,210),light,1.6)
                c.fork((230,133),(480,15),light,2)
            } else {
                for j in 0..<4 {
                    let f=(t+Double(j)/4).truncatingRemainder(dividingBy:1)
                    c.ink(light,1-f);c.ring(172,152,90+f*101,90+f*101,3)
                }
            }
        }
        render("\(kind)-wind-\(i)") { c in
            // Peripheral sparks accelerate toward the focal plane. Keep faces clear.
            for j in 0..<46 {
                let a = Double(j)*2.4
                let f = (Double(i)/13 + Double(j)*0.32).truncatingRemainder(dividingBy:1)
                let r = 1.72 - f*0.90
                let dx = cos(a)*207, dy = sin(a)*129
                c.ink(j%3 == 0 ? white : light,0.25+f*0.64)
                c.line((240+dx*r,135+dy*r),(240+dx*(r+0.14),135+dy*(r+0.14)),j%4 == 0 ? 2.2 : 1.1)
            }
            if gold {
                for x in [16.0,464.0] {
                    c.glow(x,109,45+Double(i%4)*7,light,0.62)
                    if i%4 == 1 { c.fork((x,96),(x+26,304),white,1.3) }
                }
            } else if !rush {
                c.glow(464,162,74+Double(i%4)*10,light,0.6)
                c.ink(white,1-t)
                c.ring(468,168,40+t*64,60+t*120,2.5)
            }
        }
        render("\(kind)-front-\(i)") { c in
            let x=268.0,y=146.0
            let pulse=Double(i%3)*3
            let k = min(1,max(0,(t-0.23)*2.2))
            let radius=12+30*t+pulse+20*k
            if t>0.23 {
                for (d,col) in [(1.2,mid),(1.0,light),(0.74,white)] {
                    let a=d*radius
                    c.ink(col);c.poly([(x,y-a*0.58),(x+280*k,y-a*1.82),(x+280*k,y+a*1.82),(x,y+a*0.58)])
                    c.disc(x+280*k,y,a*0.68,a*1.82)
                }
            }
            c.glow(x,y,radius*1.7,light,0.85)
            c.ink(light);c.disc(x,y,radius,radius)
            c.ink(white);c.disc(x,y,radius*0.83,radius*0.83)
            c.saveGState()
            c.clip(to:CGRect(x:212,y:0,width:268,height:270))
            c.rays(x,y,radius*0.62,77,18,1.4)
            c.restoreGState()
            if gold || rush {
                c.fork((x,y),(345+rnd(72),-12),light,1.6)
                c.fork((x,y),(92+rnd(100),282),light,1.3)
            } else {
                for n in 0...2 {
                    let wave=(t+Double(n)/3).truncatingRemainder(dividingBy:1)
                    c.ink(white,0.96-wave*0.8);c.ring(x+wave*176,y,12+wave*38,32+wave*120,2)
                }
            }
        }
    }
    for i in 0..<20 {
        render("\(kind)-vista-\(i)") { c in
            let t=Double(i)/19
            if gold { orbit(c,t) } else { column(c,t,rush,mid,light) }
            if t>0.84 {c.fillAll(light,(t-0.84)*4.8);c.fillAll(white,(t-0.84)*5.6)}
        }
    }
    for i in 0..<12 {
        render("\(kind)-ash-\(i)") { c in
            seed=544
            let t = Double(i)/11
            if i<5 {c.fillAll(white,1-t*2.6)}
            for j in 0..<80 {
                let x0 = rnd(480), x=x0+(x0-240)*t*0.83
                let y=rnd(268)-t*(160+rnd(194))+285*t*t
                let r=rnd(7)+1
                c.ink(j%2==0 ? 0x271633 : light,1-t)
                c.poly([(x-r,y),(x,y-r),(x+r*0.6,y-r*0.7),(x+r,y+r),(x-r*0.4,y+r*0.63)])
                c.ink(white,1-t);c.line((x-r,y),(x,y-r),1)
            }
        }
    }
    for i in 0..<2 {
        render("\(kind)-burst-\(i)") { c in
            c.fillAll(i==0 ? white : 0x030213)
            c.ink(i==0 ? night : light); c.rays(240,135,0,270,144,9)
            c.ink(i==0 ? night : white); c.disc(240,135,61,61)
            c.line((0,170),(480,100),5)
        }
    }
}
render("clear") { _ in }
render("embers") { c in
    seed=55
    for _ in 0..<60 {
        let x=rnd(480),y=rnd(270),r=rnd(1.3)+0.45
        c.ink(0xff8122,0.38);c.disc(x,y,r*2,r*2)
        c.ink(0xffcb48,0.96);c.disc(x,y,r,r)
    }
}

// Shared art direction for full-screen fighter cels. Quantize in virtual
// screen space, then triple the texels so bilinear sampling in IKEMEN
// keeps the stepped outline even during an animated camera push.
func arcadeCel(_ image:CGImage,_ name:String) {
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
    seed = 915
    for y in 0..<h {
        for x in 0..<w {
            let src = 4*(y*w+x)
            let luma = (Int(pixels[src])*3 + Int(pixels[src+1])*6 + Int(pixels[src+2]))/10
            let mid = max(0,1-abs(Double(luma)-130)/123)
            let grain = rnd(1)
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
    let target = dir.appendingPathComponent("arcade-"+name)
    let png = CGImageDestinationCreateWithURL(target as CFURL,UTType.png.identifier as CFString,1,nil)!
    CGImageDestinationAddImage(png,out.makeImage()!,nil)
    precondition(CGImageDestinationFinalize(png))
}
// Each sheet is a grid of four independently drawn, full-colour cels.
// Crop in source pixels, before resampling. The inset keeps the adjacent
// cell out of the filter kernel even with odd dimensions or a thin gutter.
func importForm(_ file:String) {
    let url = URL(fileURLWithPath:file)
    let source = CGImageSourceCreateWithURL(url as CFURL,nil)!
    let image = CGImageSourceCreateImageAtIndex(source,0,nil)!
    let stem = url.deletingPathExtension().lastPathComponent
    let w = image.width/2, h = image.height/2
    precondition(w>500 && h>300 && abs(Double(w)/Double(h)-16/9.0)<0.04)
    for cell in 0..<4 {
        let rect = CGRect(x:(cell%2)*w+8,y:(cell/2)*h+6,width:w-16,height:h-12)
        let tile = image.cropping(to:rect)!
        arcadeCel(tile,stem+"-\(cell).png")
    }
}

// Effects live outside the faces. The rush and the transformation inserts
// never write a new hue into the character textures.
let auraColors = [0xffc828,0x75eaff,0xff432c,0x27d9ff,0xc738ff]
for (k,color) in auraColors.enumerated() {
    for i in 0..<10 {
        seed = UInt32(9128+i)
        render("surge-\(k+1)-\(i)") { c in
            for j in 0..<55 {
                let side = j%2 == 0 ? 1.0 : -1.0
                let x = 240+side*(132+rnd(110))
                let y = ((Double(j)*0.618+Double(i)/10).truncatingRemainder(dividingBy:1))*360-20
                let length = 22+rnd(92)
                c.ink(j%3 == 1 ? white : color, 0.52+rnd(0.44))
                c.poly([(x,270-y),(x+side*length*0.26,270-y-length),(x+side*3,276-y)])
            }
            for side in [-1.0,1.0] {
                let x = 240+side*(213+sin(Double(i)*1.25)*18)
                c.glow(x,226,76,color,0.52)
                if k == 1 || k == 4 {
                    c.fork((x,268),(x-side*33,42+rnd(62)),color,1.4)
                }
                for j in 0..<10 {
                    let f = (Double(i)/10+Double(j)*0.163).truncatingRemainder(dividingBy:1)
                    let u = 240+side*(128+Double((j*37)%104)+36*f), v=290-312*f
                    let r = Double(j%5)+1.0
                    c.ink(night);c.poly([(u-r,v),(u,v-r),(u+r,v),(u+1,v+r)])
                    c.ink(color);c.line((u-r,v),(u,v-r),1.3)
                }
            }
        }
    }
}
for file in CommandLine.arguments.dropFirst(2) {
    if file.contains("/forms/") || file.hasSuffix("vegeta_hakai.png") {
        importForm(file)
    } else {
        let url = URL(fileURLWithPath:file)
        let src = CGImageSourceCreateWithURL(url as CFURL,nil)!
        arcadeCel(CGImageSourceCreateImageAtIndex(src,0,nil)!,url.lastPathComponent)
    }
}


// Beam cels share the same three stepped light bands. The moving silhouette,
// thin streaks and pressure arcs animate separately from the projectile physics.
struct Ki {
    let edge, middle, rim: Int
    init(_ a:Int,_ b:Int,_ c:Int) {edge=a; middle=b; rim=c}
}
let colors = [Ki(0xf25013,0xffae19,0xfff275), Ki(0x084af0,0x00bcff,0x91ffff),
              Ki(0x5814bb,0xbc42ff,0xffa4fa), Ki(0x0b38da,0x009aff,0x4bfaff),
              Ki(0xf6610a,0xffbb00,0xfff640), Ki(0x5312bc,0xde54fd,0xffcf69)]
func beamCel(_ group:Int,_ idx:Int,_ w:Int,_ h:Int,_ draw:(CGContext)->Void) {
    let c = CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,
                      space:space,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
    c.setShouldAntialias(false)
    c.translateBy(x:0,y:CGFloat(h/2))
    draw(c)
    let url = dir.appendingPathComponent("ki-\(group)-\(idx).png")
    let png = CGImageDestinationCreateWithURL(url as CFURL,UTType.png.identifier as CFString,1,nil)!
    CGImageDestinationAddImage(png,c.makeImage()!,nil)
    precondition(CGImageDestinationFinalize(png))
}

for frame in 0..<8 {
    let t = Double(frame)/8, phase = t*6.283185
    for (kind,p) in colors.enumerated() {
        seed = UInt32(3501+frame*7+kind)
        let wide = kind>=3, width = wide ? 960 : 640
        let r = (wide ? 70.0 : 41.0)*(1+0.055*sin(phase*2))
        let idx = kind*10+frame
        let bands = [(1.58,p.edge,0.12),(1.31,p.middle,0.27),(1.11,p.edge,0.97),
                     (1.0,p.middle,1.0),(0.84,p.rim,1.0),(0.645,white,1.0)]
        beamCel(2800,idx,width,wide ? 300 : 192) { c in
            for (fraction,color,alpha) in bands {
                var points = [P]()
                for sign in [1.0,-1.0] {
                    for j in 0...80 {
                        let u = sign>0 ? Double(j)/80 : 1-Double(j)/80
                        let wave = sin(u*16-phase*2+sign)*0.07+sin(u*38-phase*3)*0.034
                        let side = (fraction+wave+rnd(0.068))*(1+0.16*pow(1-u,6))
                        points.append((u*Double(width),sign*r*side))
                    }
                }
                c.ink(color,alpha);c.poly(points)
            }
            for j in 0..<32 {
                let x = (Double(j)*0.38196+t).truncatingRemainder(dividingBy:1)*Double(width)
                let sign = j%2==0 ? 1.0 : -1.0
                let y = sign*r*(0.62+rnd(0.95))
                c.ink(j%3==0 ? p.rim:white,0.91)
                c.poly([(x,y),(x-rnd(110)-30,y+sign*rnd(10)),(x-8,y+sign*rnd(6))])
            }
            if wide {
                for j in 0..<2 {
                    let x = Double(width)*(t+Double(j)/2).truncatingRemainder(dividingBy:1)
                    let k = j==0 ? 1.0 : -1.0
                    c.fork((x-84,k*r*0.9),(x+89,k*r*1.28),p.rim,1.8)
                }
            }
        }
        for g in [2801,2802] {
            let head = g==2801
            beamCel(g,idx,400,360) { c in
                c.translateBy(x:200,y:0)
                let size = head ? (wide ? 95.0 : 59.0) : (wide ? 91.0 : 63.0)
                let radius = size*(1+sin(phase*2)*0.048)
                let rx = radius*(head ? 1.28 : 0.93)
                c.glow(0,0,radius*1.93,p.middle)
                for (f,col,a) in bands {
                    c.ink(col,a);c.disc(0,0,rx*f,radius*f)
                    if head {
                        let neck = radius*f*0.54
                        c.poly([(-158,neck),(-14,radius*f*0.98),(0,0),(-14,-radius*f*0.98),(-158,-neck)])
                    }
                }
                for j in 0..<21 {
                    let angle = Double(j)*2.4+phase
                    let dx = cos(angle), dy = sin(angle)
                    let x = dx*rx, y = dy*radius
                    let m = 1.03+rnd(0.57)
                    c.ink(j%2==0 ? p.rim:white)
                    let tx = head ? x-35-rnd(110) : x*m
                    c.poly([(x*0.76,y*0.76),(tx,y*m),(x*0.87+dy*6,y*0.86-dx*6)])
                }
            }
        }
    }
    seed = UInt32(974+frame)
    beamCel(2803,frame,440,420) { c in
        c.translateBy(x:220,y:0)
        let radius = 45.0 + 5*sin(phase*2)
        c.glow(0,0,156,0xfffaf0,0.56)
        for i in 0..<34 {
            let a = Double(i)*2.4+phase, dx=cos(a), dy=sin(a)
            let length = 93+rnd(97), w=2+rnd(9)
            c.ink(i%4 == 0 ? 0xffe975 : white)
            c.poly([(dx*44-dy*w,dy*44+dx*w),(dx*length,dy*length),(dx*56+dy*w,dy*56-dx*w)])
        }
        for sign in [-1.0,1.0] {
            for j in 0..<2 {
                let x = (rnd(2)-1)*(j==0 ? 129 : 62)
                let y = sign*(124+rnd(68))
                c.fork((0,0),(x,y),j==0 ? 0x71efff:0xffd84d,2.3)
            }
            for i in 0..<2 {
                let u = (t+Double(i)/2).truncatingRemainder(dividingBy:1)
                c.ink(white,1-u)
                c.ring(0,0,22+u*38,55+u*143,5*(1-u))
            }
        }
        // A narrow incandescent pinch throws needles above and below the
        // collision. Elliptical fronts peel away from it on alternating cels.
        for k in 0..<3 {
            let angle = phase*0.25+Double(k)*2.094
            c.saveGState()
            c.rotate(by:angle)
            c.ink(0xfffbd5)
            c.poly([(-11,0),(0,173),(13,0),(0,-119)])
            c.restoreGState()
        }
        for j in 0..<2 {
            let u = (t+Double(j)/2).truncatingRemainder(dividingBy:1)
            for sign in [-1.0,1.0] {
                let x = sign*(18+65*u)
                c.ink(white,1-u)
                c.ring(x,0,16+u*32,51+u*86,5-3*u)
            }
        }
        c.ink(0xffefac);c.disc(0,0,radius*1.2,radius*1.49)
        c.ink(white);c.disc(0,0,radius*1.04,radius*1.36)
    }
}

// A dark, rotating mass. Break its rim into independently moving hooks
// and fragments rather than adding white light over the core.
for frame in 0..<8 {
    let u = Double(frame) / 8
    let angle = u * 2 * Double.pi
    seed = 3400 + UInt32(frame)
    beamCel(2960,frame,256,256) { c in
        c.translateBy(x:128,y:0)
        let r = 81.0 + sin(2*angle)*2.0
        c.glow(0,0,128,0xb314ff)
        c.ink(0x7413ce); c.disc(0,0,r+9,r+9)
        c.ink(0xff59ff); c.disc(0,0,r+5,r+5)
        c.ink(white); c.disc(0,0,r+2,r+2)
        c.ink(0x150524); c.disc(0,0,r,r)
        for k in 0..<130 {
            let a = angle + rnd(6.284)
            let d = 32 + rnd(50)
            let span = 0.16 + rnd(0.6)
            let tint = d < 49 ? 0x240634 : (d < 71 ? 0x481077 : 0xba34df)
            c.ink(tint)
            c.poly([(cos(a)*d,sin(a)*d),(cos(a+span*0.5)*(d-2),sin(a+span*0.5)*(d-2)),
                    (cos(a+span)*(d-17),sin(a+span)*(d-17)),(cos(a+span*0.5)*(d-10),sin(a+span*0.5)*(d-10))])
            if k%2 == 0 {
                let peak = 88+rnd(33)
                c.ink(k%3 == 0 ? white : 0xf365ff)
                c.poly([(84*cos(a),84*sin(a)),(89*cos(a+0.09),89*sin(a+0.09)),(peak*cos(a+0.23),peak*sin(a+0.23))])
            }
        }
        for i in 0..<5 {
            let a = Double(i)*1.257 + angle
            c.fork((72*cos(a),72*sin(a)),(116*cos(a+0.55),116*sin(a+0.55)),0xd71eff,1.3)
        }
    }
    beamCel(2961,frame,288,288) { c in
        c.translateBy(x:144,y:0)
        let r = 126 * sqrt(u+0.07)
        c.ink(0xcf2bfa,1-u); c.disc(0,0,r,r)
        c.ink(frame == 0 ? white : night,1-u); c.disc(0,0,r*0.92,r*0.92)
        c.ink(white,1-u); c.ring(0,0,r,r,6*(1-u))
        c.ring(0,0,r*1.13,r*0.20,5*(1-u))
        for k in 0..<90 {
            let a = Double(k)*2.4
            let d = r*0.63+rnd(49)
            let x = d*cos(a), y = d*sin(a)
            let w = (1-u)*rnd(11)+1
            c.ink([0x230439,0x9016aa,0xfeb1ff,white][k%4])
            c.poly([(x-w,y),(x+2,y+w),(x+w,y-2),(x,y-w*1.3)])
        }
    }
}

// SSJ2 punch cutaway: a pressure front through the clouds. No beam core.
// Motion is in three planes: distant sky, concentric wakes and tumbling grit.
func wakeShot(_ c:CGContext, _ frame:Int) {
    let t = Double(frame)/19
    c.fillAll(0x141432)
    for band in 0..<30 {
        let b = Double(band)/30.0
        c.ink(0x171434 + (Int(66*b)<<16) + (Int(38*b)<<8) + Int(58*b))
        c.fill(CGRect(x:0,y:Double(band)*7,width:480,height:7))
    }
    let x = 54 + 445*(1-pow(1-t,1.6))
    let y = 168 - 84*t
    c.glow(x,y,193,0xff8c28,0.7)
    seed = 152
    for k in 0..<135 {
        let s = rnd(1)
        let u = rnd(720)-t*130*s-82, v = 38+rnd(195)
        let width = 16+s*100
        let sweep = max(0,1-abs(x-u)/112)
        let lift = (v < 132 ? -1.0 : 1.0)*sweep*22*s
        c.ink(k%4 == 1 ? 0xf89570 : 0xfae4c3, 0.25+s*0.4)
        c.poly([(u,v+lift),(u+width*0.28,v+lift-s*4),(u+width,v-6+lift)])
    }
    for layer in 0..<2 {
        c.ink(layer == 0 ? 0x27163c : 0x120e2a)
        var ridge:[P] = [(0,270)]
        for i in -1...64 {
            let xx = Double(i)*11-t*Double(54+layer*85)
            let yy = 194 + Double(layer)*34 + rnd(24) - 17*sin(Double(i)*0.47)
            ridge.append((xx,yy))
        }
        ridge.append((480,270)); c.poly(ridge)
    }
    for k in 0..<5 {
        let age = t - Double(k)*0.135
        if age < 0 { continue }
        let px = x - age*350
        let py = y + age*70
        c.saveGState()
        c.translateBy(x:px,y:py); c.rotate(by:-0.19)
        let h = 13 + 178*sqrt(age)
        let a = min(1,1.52-age*1.85)
        c.ink(0xff891a,a); c.ring(0,0,h*0.27,h,11)
        c.ink(0xffec79,a); c.ring(-2,0,h*0.27,h,7)
        c.ink(white,a); c.ring(2,0,h*0.27,h,3)
        c.ink(0xb9faff,a); c.ring(-9,0,h*0.31,h*1.10,1.5)
        c.restoreGState()
    }
    seed = 56
    for _ in 0..<65 {
        let u = rnd(775)-310*t, v = rnd(270)
        let a = rnd(7)+t*11, r = 2+rnd(6)
        c.ink(0x100723)
        c.poly([(u+cos(a)*r,v+sin(a)*r),(u+r,v-r*0.27),(u-r,v-r),(u-0.6*r,v+r)])
        c.ink(0xffb432); c.line((u-r,v-r),(u+r,v-0.27*r),1)
    }
    seed = UInt32(512+frame)
    c.ink(white,0.85); c.rays(x,y,25,300,60,3.5)
    c.glow(x,y,63,0xffd52e)
    c.ink(white); c.disc(x,y,14,12)
    if frame < 13 { c.fork((x-85,y+88),(x+4,y-71),0x2abaff,1.6) }
    c.ink(0x080620,0.22)
    for i in stride(from:0,to:270,by:3) { c.fill(CGRect(x:0,y:i,width:480,height:1)) }
}
for i in 0..<20 {
    render("wake-\(i)") { c in wakeShot(c,i) }
}
