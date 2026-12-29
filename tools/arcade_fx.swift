// Bake original stepped impact shapes and depth particles into transparent PNGs.
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let output = URL(fileURLWithPath: CommandLine.arguments[1])
let heat = [0x451336, 0xD52D26, 0xFF7D20, 0xFFE654, 0xFFFEDE]
let frost = [0x19154D, 0x304CB2, 0x18B4F3, 0x85FFFF, 0xFAFFFF]

func sprite(_ name: String, _ width: Int, _ height: Int, draw: (CGContext) -> Void) {
    let space = CGColorSpaceCreateDeviceRGB()
    let info = CGImageAlphaInfo.premultipliedLast.rawValue
    let small = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                          bytesPerRow: 0, space: space, bitmapInfo: info)!
    small.setShouldAntialias(false)
    draw(small)
    let full = CGContext(data: nil, width: width * 3, height: height * 3, bitsPerComponent: 8,
                         bytesPerRow: 0, space: space, bitmapInfo: info)!
    full.interpolationQuality = .none
    full.draw(small.makeImage()!, in: CGRect(x: 0, y: 0, width: width * 3, height: height * 3))
    let path = output.appendingPathComponent(name + ".png")
    let file = CGImageDestinationCreateWithURL(path as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(file, full.makeImage()!, nil)
    precondition(CGImageDestinationFinalize(file))
}

extension CGContext {
    func ink(_ color: Int, alpha: CGFloat = 1) {
        setFillColor(red: CGFloat(color >> 16) / 255, green: CGFloat((color >> 8) & 255) / 255,
                     blue: CGFloat(color & 255) / 255, alpha: alpha)
    }

    func shard(_ x: Double, _ y: Double, length: Double, width: Double) {
        move(to: CGPoint(x: x, y: y))
        addLine(to: CGPoint(x: x + length * 0.23, y: y + width))
        addLine(to: CGPoint(x: x + length, y: y + width * 0.2))
        addLine(to: CGPoint(x: x + length * 0.31, y: y - width * 0.68))
        closePath()
        fillPath()
    }
}

for group in 2350...2352 {
    let palette = group == 2352 ? frost : heat
    let size = group == 2351 ? 104 : 68
    for frame in 0..<5 {
        sprite("\(group)-\(frame)", size, size) { context in
            context.translateBy(x: CGFloat(size / 2), y: CGFloat(size / 2))
            let radius = Double(size) * 0.47
            let reach = [0.62, 1.0, 0.96, 0.91, 0.99][frame] * radius
            let gap = [0.0, 0.0, 0.24, 0.58, 0.83][frame] * radius
            let rays = group == 2351 ? 16 : 12
            for layer in 0..<5 {
                context.ink(palette[layer])
                for ray in 0..<rays {
                    context.saveGState()
                    let angle = Double(ray) * 2 * Double.pi / Double(rays)
                    context.rotate(by: angle + 0.19 + sin(Double(ray * 37)) * 0.11)
                    let weight = ray % 3 == 0 ? 1.0 : 0.63 + 0.13 * cos(Double(ray * 51))
                    let length = (reach - gap) * weight * (1 - 0.115 * Double(layer))
                    let thickness = radius * [0.16, 0.145, 0.098, 0.044, 0.021][frame]
                    context.shard(gap * weight - 0.5, 0, length: length, width: max(0.6, thickness * (1 - Double(layer) * 0.16)))
                    context.restoreGState()
                }
            }
            if frame < 3 {
                context.ink(palette[4])
                let core = radius * [0.36, 0.27, 0.13][frame]
                context.fillEllipse(in: CGRect(x: -core, y: -core, width: core * 2, height: core * 2))
            }
        }
    }
}

for frame in 0..<3 {
    sprite("2353-\(frame)", 104, 60) { context in
        for row in 0..<9 {
            let reach = Double(85 + row * 13 % 19)
            let start = Double(row * 29 % 34 + frame * 21)
            let y = Double(5 + row * 6)
            context.ink(row % 2 == 0 ? 0x36AFFF : 0xFFE05B, alpha: 0.8)
            context.shard(reach, y, length: start - reach, width: 1.8)
            context.ink(0xFFFEF0)
            context.shard(reach, y, length: (start - reach) * 0.77, width: 1)
        }
    }
}

// A sparse repeating sheet drifts across the depth planes, behind the fighters.
sprite("motes", 320, 240) { context in
    for i in 0..<29 {
        let x = (i * 83 + i * i * 13) % 320
        let y = (i * 121 + i * i * 23) % 240
        context.ink(i % 3 == 0 ? 0xFFBB59 : 0xFFF6CA, alpha: 0.7)
        context.fill(CGRect(x: x, y: y, width: 1 + i % 2, height: 1))
        if i % 4 == 0 {
            context.ink(0xFFE0A1, alpha: 0.28)
            context.fill(CGRect(x: x-1, y: y-1, width: 4, height: 3))
        }
    }
}

// Broken pressure fronts. The underside is cooler than the sunlit lip.
// Angular gaps leave the point of contact readable as the front expands.
for group in 2354...2356 {
    for frame in 0..<6 {
        sprite("\(group)-\(frame)", 176, 144) { c in
            let t = Double(frame) / 5
            let size = 0.35 + 0.65 * (1 - (1-t)*(1-t))
            c.translateBy(x:88,y:72)
            func curl(_ x:Double,_ y:Double,_ rx:Double,_ ry:Double,_ from:Double,_ sweep:Double,_ width:Double) {
                for layer in 0...1 {
                    let opacity = (1-0.82*t) * (layer == 0 ? 0.42 : 0.91)
                    c.ink(layer == 0 ? 0x6AC9FA : 0xFFFEED,alpha:opacity)
                    for j in 0...48 {
                        let u = Double(j <= 24 ? j : 48-j)/24
                        let angle = from + u*sweep
                        let lip = (j < 24 ? 1.0 : -1.0)*sin(.pi*u)*width*(1-0.72*t)*(layer == 0 ? 1.25 : 0.52)
                        let point = CGPoint(x:x+(rx+lip)*cos(angle), y:y+(ry+lip)*sin(angle))
                        if j == 0 { c.move(to:point) } else { c.addLine(to:point) }
                    }
                    c.closePath()
                    c.fillPath()
                }
            }
            if group == 2354 { // horizontal wake
                for sign in [-1.0,1.0] {
                    curl(-12-t*13, sign*12, 66, 25+15*t, sign*0.2, sign*(2.45-t), 2.3)
                    curl(-26, sign*11, 56, 19+14*t, sign*0.8, sign*1.86, 0.9)
                }
            } else if group == 2355 { // rising helix and pressure at the boots
                curl(0,-55+8*t, 74*size, 10*size, 0.1+t, 5.2-t*2, 2)
                for sign in [-1.0,1.0] {
                    curl(sign*60, 16*t, 44-15*t, 63, sign>0 ? 2.15+t : 1-t, sign*2.18, 2.7)
                }
            } else {
                for k in 0...4 {
                    let angle = Double(k)*1.2566+t*0.71
                    let radius = (k%2 == 0 ? 67.0 : 60.0)*size
                    curl(0,0,radius*1.13,radius,angle,1.08-t*0.65,2.3)
                    if k%2 == 0 { curl(0,0,radius*1.24,radius*1.06,angle+0.2,0.7,1) }
                }
            }
        }
    }
}

// Trailing edge of a rising fist, a turning boot, a downward strike and a
// straight. Draw the sweep behind the limb and let its tail break up first.
for group in 2357...2360 {
    for frame in 0..<4 {
        sprite("\(group)-\(frame)", 96, 96) { c in
            let turn = group == 2357 ? 1.16 : group == 2359 ? -0.85 : group == 2358 ? 0.33 : 0.0
            c.translateBy(x:48,y:48)
            c.rotate(by:turn)
            for i in 0..<3 {
                let arc = [2357:13.0,2358:9.0,2359:-13.0,2360:1.0][group]!
                let start = [0.0,0.06,0.32,0.68][frame] + Double(i)*0.045
                let end = [0.60,0.95,1.0,1.0][frame] - Double(i)*0.09
                if start >= end { continue }
                let width = [1.0,2.3,1.6,0.75][frame] * (i==0 ? 1 : 0.45)
                let lane = [0.0,6.0,-5.0][i]
                c.ink(i == 0 ? 0xFFFFE5 : (group == 2360 ? 0xD19AFF : 0x94E7FF),
                      alpha: [0.55,0.9,0.67,0.36][frame])
                for j in 0...32 {
                    let u = Double(j <= 16 ? j : 32-j)/16
                    let t = start + (end-start)*u
                    let x = t*81-42
                    let y = lane*(1.3-t) + arc*(4*t*(1-t)-0.55)
                    let edge = (j <= 16 ? width : -width) * sin(.pi*u) * (0.35+u)
                    let p = CGPoint(x:x,y:y+edge)
                    if j==0 { c.move(to:p) } else { c.addLine(to:p) }
                }
                c.closePath()
                c.fillPath()
            }
        }
    }
}
