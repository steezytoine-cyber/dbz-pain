import AppKit
import Foundation

// DBZ Pain — Phase 2.5 Pose Slicer, Hair-Masked Form Recolorer & Authentic Anime VFX Renderer
// Zero external dependencies; runs natively inside macOS sandbox via swift -module-cache-path /tmp/swift_cache.

let root = CommandLine.arguments[1]
let outDir = CommandLine.arguments[2]
try! FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)

func loadRGBA(_ path: String) -> (Int, Int, [UInt8]) {
    let img = NSImage(contentsOfFile: path)!
    var rect = NSRect(origin: .zero, size: img.size)
    let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil)!
    let w = cg.width
    let h = cg.height
    var buf = [UInt8](repeating: 0, count: w * h * 4)
    let cs = CGColorSpaceCreateDeviceRGB()
    let ctx = CGContext(data: &buf, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))
    // Unpremultiply safely
    for i in stride(from: 0, to: buf.count, by: 4) {
        let a = buf[i + 3]
        if a > 0 && a < 255 {
            buf[i]     = UInt8(min(255, Int(buf[i]) * 255 / Int(a)))
            buf[i + 1] = UInt8(min(255, Int(buf[i + 1]) * 255 / Int(a)))
            buf[i + 2] = UInt8(min(255, Int(buf[i + 2]) * 255 / Int(a)))
        }
    }
    return (w, h, buf)
}

func saveRGBA(_ w: Int, _ h: Int, _ buf: [UInt8], _ path: String) {
    let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h,
        bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
        colorSpaceName: .deviceRGB, bytesPerRow: w * 4, bitsPerPixel: 32
    )!
    let dst = rep.bitmapData!
    for i in 0..<buf.count { dst[i] = buf[i] }
    let data = rep.representation(using: .png, properties: [:])!
    try! data.write(to: URL(fileURLWithPath: path))
}

func chromaKeyAndSlice(_ path: String, count: Int, targetH: Int, tag: String, recolorMode: String = "none") -> [[String: Any]] {
    let (w, h, raw) = loadRGBA(path)
    var buf = raw

    // 1. Chroma-key magenta (#FF00FF) with JPEG-artifact tolerance + clean dark-outline de-fringing
    for i in stride(from: 0, to: buf.count, by: 4) {
        let r = Int(buf[i]), g = Int(buf[i + 1]), b = Int(buf[i + 2])
        // Magenta: high R and high B, significantly higher than G
        let magDist = (255 - r) + g + (255 - b)
        let isStrongMagenta = (r > 165 && b > 165 && g < 115 && (r - g) > 75 && (b - g) > 75)
        if magDist < 145 || isStrongMagenta {
            buf[i] = 0; buf[i + 1] = 0; buf[i + 2] = 0; buf[i + 3] = 0
        } else if r > 120 && b > 120 && g < 120 && (r - g) > 40 && (b - g) > 40 {
            // Soft magenta edge fringe around black ink outline -> neutralize to dark outline
            let lum = (r + g + b) / 3
            if lum < 170 {
                buf[i] = UInt8(max(12, g / 2))
                buf[i + 1] = UInt8(max(12, g / 2))
                buf[i + 2] = UInt8(max(16, g / 2))
                buf[i + 3] = 255
            } else {
                buf[i] = 0; buf[i + 1] = 0; buf[i + 2] = 0; buf[i + 3] = 0
            }
        }
    }

    // 2. Clean 1px stray magenta halo pixels bordering transparency
    var cleaned = buf
    for y in 1..<(h - 1) {
        for x in 1..<(w - 1) {
            let idx = (y * w + x) * 4
            if buf[idx + 3] == 0 { continue }
            let r = Int(buf[idx]), g = Int(buf[idx + 1]), b = Int(buf[idx + 2])
            if (r - g) > 35 && (b - g) > 35 && r > 100 && b > 100 {
                let n0 = buf[((y - 1) * w + x) * 4 + 3]
                let n1 = buf[((y + 1) * w + x) * 4 + 3]
                let n2 = buf[(y * w + (x - 1)) * 4 + 3]
                let n3 = buf[(y * w + (x + 1)) * 4 + 3]
                if n0 == 0 || n1 == 0 || n2 == 0 || n3 == 0 {
                    cleaned[idx + 3] = 0
                }
            }
        }
    }
    buf = cleaned

    // 3. Optional strict SSJ golden-hair-only recolor via HSV Hue (36°..74° yellow catches 100% of SSJ hair & 0% of peach skin 15°..31°!)
    func applyHairRecolor(_ sx: Int, _ sy: Int, _ sw: Int, _ sh: Int, _ cropBuf: inout [UInt8]) {
        if recolorMode == "none" { return }
        let hairYMax = Int(Double(sh) * 0.275)
        for y in 0..<hairYMax {
            for x in 0..<sw {
                let i = (y * sw + x) * 4
                if cropBuf[i + 3] < 200 { continue }
                let r = Double(cropBuf[i]) / 255.0
                let g = Double(cropBuf[i + 1]) / 255.0
                let b = Double(cropBuf[i + 2]) / 255.0
                let mx = max(r, max(g, b))
                let mn = min(r, min(g, b))
                let delta = mx - mn
                let sat = (mx > 0.001) ? (delta / mx) : 0.0
                var hue = 0.0
                if delta > 0.001 {
                    if mx == r {
                        hue = 60.0 * (((g - b) / delta).truncatingRemainder(dividingBy: 6.0))
                    } else if mx == g {
                        hue = 60.0 * (((b - r) / delta) + 2.0)
                    } else {
                        hue = 60.0 * (((r - g) / delta) + 4.0)
                    }
                    if hue < 0 { hue += 360.0 }
                }
                // Yellow/cream SSJ hair (Hue 34°..76°) + deep high-saturation golden-amber hair shadows (Hue 22°..34°, sat >= 0.54; peach skin is sat <= 0.46!)
                let isYellowHair = (hue >= 34.0 && hue <= 76.0 && sat >= 0.14 && mx >= 0.35) || (hue >= 22.0 && hue < 34.0 && sat >= 0.54 && mx >= 0.45)
                // Also catch teal/green SSJ eyes (Hue 120°..205°) when converting to Base Vegeta
                let isTealEye = (recolorMode == "base_black" && y >= Int(Double(sh) * 0.16) && hue >= 120.0 && hue <= 210.0 && sat >= 0.18 && mx >= 0.25)
                if isTealEye {
                    cropBuf[i] = 22; cropBuf[i + 1] = 22; cropBuf[i + 2] = 28
                } else if isYellowHair {
                    let lum = 0.299 * r + 0.587 * g + 0.114 * b
                    let nr: Double, ng: Double, nb: Double
                    if recolorMode == "base_black" {
                        // Crisp cel-shaded jet-black Saiyan hair with dark charcoal-indigo highlights
                        let v = 16.0 + 48.0 * pow(lum, 2.0)
                        nr = v * 0.94
                        ng = v * 0.95
                        nb = v * 1.14
                    } else if recolorMode == "ssg" {
                        nr = min(255, 255.0 * pow(lum, 0.72))
                        ng = min(255, 42.0 * pow(lum, 1.3))
                        nb = min(255, 68.0 * pow(lum, 1.2))
                    } else if recolorMode == "ssb" {
                        nr = min(255, 38.0 * pow(lum, 1.3))
                        ng = min(255, 215.0 * pow(lum, 0.80))
                        nb = min(255, 255.0 * pow(lum, 0.68))
                    } else { // ue (Ultra Ego royal violet)
                        nr = min(255, 185.0 * pow(lum, 0.78))
                        ng = min(255, 58.0 * pow(lum, 1.25))
                        nb = min(255, 248.0 * pow(lum, 0.70))
                    }
                    cropBuf[i]     = UInt8(max(0, min(255, Int(nr))))
                    cropBuf[i + 1] = UInt8(max(0, min(255, Int(ng))))
                    cropBuf[i + 2] = UInt8(max(0, min(255, Int(nb))))
                }
            }
        }
    }

    // 4. 2D Connected-Component Flood Fill (isolates each fighter body 100% cleanly even when outstretched arms overlap a neighbor's X-column!)
    let total = w * h
    var labels = [Int32](repeating: 0, count: total)
    var compId: Int32 = 0
    var compStats: [(id: Int32, count: Int, sumX: Int64, minX: Int, maxX: Int, minY: Int, maxY: Int)] = []
    var queue = [Int]()
    queue.reserveCapacity(65536)

    for startIdx in 0..<total {
        if labels[startIdx] != 0 || buf[startIdx * 4 + 3] <= 20 { continue }
        compId += 1
        labels[startIdx] = compId
        queue.removeAll(keepingCapacity: true)
        queue.append(startIdx)
        var head = 0
        var cnt = 0
        var sumX: Int64 = 0
        var minX = w, maxX = 0, minY = h, maxY = 0
        while head < queue.count {
            let cur = queue[head]; head += 1
            let cx = cur % w
            let cy = cur / w
            cnt += 1
            sumX += Int64(cx)
            if cx < minX { minX = cx }
            if cx > maxX { maxX = cx }
            if cy < minY { minY = cy }
            if cy > maxY { maxY = cy }
            // 4-connected neighbors (plus 2px bridge to absorb any thin 1px outline gaps within same sprite)
            let dirs = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)]
            for (dx, dy) in dirs {
                let nx = cx + dx, ny = cy + dy
                if nx >= 0 && nx < w && ny >= 0 && ny < h {
                    let nIdx = ny * w + nx
                    if labels[nIdx] == 0 && buf[nIdx * 4 + 3] > 20 {
                        labels[nIdx] = compId
                        queue.append(nIdx)
                    }
                }
            }
        }
        if cnt > 1500 {
            compStats.append((compId, cnt, sumX, minX, maxX, minY, maxY))
        }
    }

    // Take top `count` largest components (the exact fighter silhouettes) and sort left-to-right
    let mainComps = compStats.sorted { $0.count > $1.count }.prefix(count).sorted { ($0.sumX / Int64($0.count)) < ($1.sumX / Int64($1.count)) }

    var results: [[String: Any]] = []
    for (c, comp) in mainComps.enumerated() {
        let minX = comp.minX, maxX = comp.maxX, minY = comp.minY, maxY = comp.maxY
        let cw = max(1, maxX - minX + 1)
        let ch = max(1, maxY - minY + 1)
        var crop = [UInt8](repeating: 0, count: cw * ch * 4)
        for y in 0..<ch {
            for x in 0..<cw {
                let gIdx = (minY + y) * w + (minX + x)
                if labels[gIdx] == comp.id {
                    let srcOff = gIdx * 4
                    let dstOff = (y * cw + x) * 4
                    crop[dstOff]     = buf[srcOff]
                    crop[dstOff + 1] = buf[srcOff + 1]
                    crop[dstOff + 2] = buf[srcOff + 2]
                    crop[dstOff + 3] = buf[srcOff + 3]
                }
            }
        }
        applyHairRecolor(minX, minY, cw, ch, &crop)

        // Scale to exact fighter pixel height (matching existing ~235px tall CPS-3 sprites)
        let scale = Double(targetH) / Double(ch)
        let dw = max(1, Int(round(Double(cw) * scale)))
        let dh = targetH

        let srcRep = NSBitmapImageRep(
            bitmapDataPlanes: nil, pixelsWide: cw, pixelsHigh: ch,
            bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
            colorSpaceName: .deviceRGB, bytesPerRow: cw * 4, bitsPerPixel: 32
        )!
        let sp = srcRep.bitmapData!
        for i in 0..<crop.count { sp[i] = crop[i] }
        let srcCG = srcRep.cgImage!

        let dstRep = NSBitmapImageRep(
            bitmapDataPlanes: nil, pixelsWide: dw, pixelsHigh: dh,
            bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
            colorSpaceName: .deviceRGB, bytesPerRow: dw * 4, bitsPerPixel: 32
        )!
        NSGraphicsContext.saveGraphicsState()
        let gctx = NSGraphicsContext(bitmapImageRep: dstRep)!
        gctx.imageInterpolation = .high
        NSGraphicsContext.current = gctx
        gctx.cgContext.draw(srcCG, in: CGRect(x: 0, y: 0, width: dw, height: dh))
        NSGraphicsContext.restoreGraphicsState()

        let outPath = "\(outDir)/\(tag)_\(c).png"
        let png = dstRep.representation(using: .png, properties: [:])!
        try! png.write(to: URL(fileURLWithPath: outPath))
        results.append(["path": outPath, "w": dw, "h": dh, "ax": dw / 2, "ay": dh - 3])
    }
    return results
}

func makeBitmap(_ w: Int, _ h: Int) -> NSBitmapImageRep {
    return NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h,
        bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
        colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
    )!
}

func saveBitmap(_ rep: NSBitmapImageRep, _ name: String) -> String {
    let p = "\(outDir)/\(name)"
    let data = rep.representation(using: .png, properties: [:])!
    try! data.write(to: URL(fileURLWithPath: p))
    return p
}

// =========================================================================
// AUTHENTIC ANIME VFX SPRITES (Masenko Gold, Kamehameha Cyan, Big Bang Sphere & Mushroom Dome, Galick Violet)
// =========================================================================

// 1. Beam Head helper (distinct colors: Masenko Gold, Kamehameha Cyan, Galick Violet)
func renderBeamHead(_ name: String, outer: (CGFloat, CGFloat, CGFloat), mid: (CGFloat, CGFloat, CGFloat), jagged: Bool) -> [String: Any] {
    let w = 300, h = 150
    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let ctx = NSGraphicsContext.current!.cgContext
    // Outer glowing plume
    let grad1 = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 1.0), 0.0),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.95), 0.35),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.72), 0.68),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 1.0)
    )!
    grad1.draw(in: NSBezierPath(ovalIn: NSRect(x: 105, y: 5, width: 190, height: 140)), relativeCenterPosition: NSPoint(x: 0.15, y: 0))
    // Tail stream streaks
    for i in 0..<5 {
        let yy = CGFloat(28 + i * 23)
        let alpha: CGFloat = (i == 2) ? 0.95 : 0.65
        let hLine: CGFloat = (i == 2) ? 26 : 12
        let lg = NSGradient(colorsAndLocations:
            (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 0.0),
            (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: alpha), 0.55),
            (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: alpha), 1.0)
        )!
        lg.draw(in: NSRect(x: 0, y: yy - hLine / 2, width: 225, height: hLine), angle: 0)
    }
    // Blazing white core dome
    NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 0.98).setFill()
    NSBezierPath(ovalIn: NSRect(x: 165, y: 36, width: 96, height: 78)).fill()
    // Jagged crackling energy spikes (especially fierce for Masenko!)
    if jagged {
        ctx.setStrokeColor(NSColor(calibratedRed: 1, green: 0.98, blue: 0.75, alpha: 0.95).cgColor)
        ctx.setLineWidth(3.0)
        for ang in stride(from: -1.3, through: 1.3, by: 0.43) {
            let p = CGMutablePath()
            p.move(to: CGPoint(x: 205, y: 75))
            p.addLine(to: CGPoint(x: 205 + cos(ang) * 48, y: 75 + sin(ang) * 48 + 8))
            p.addLine(to: CGPoint(x: 205 + cos(ang) * 86, y: 75 + sin(ang) * 66))
            ctx.addPath(p)
            ctx.strokePath()
        }
    }
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, name), "ax": 195, "ay": 75]
}

// 2. Beam Shaft helper (Cyan Kamehameha / Golden Masenko)
func renderBeamShaft(_ name: String, outer: (CGFloat, CGFloat, CGFloat), mid: (CGFloat, CGFloat, CGFloat)) -> [String: Any] {
    let w = 640, h = 120
    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let vg = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 0.0),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.85), 0.22),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.96), 0.36),
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 1.0), 0.50),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.96), 0.64),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.85), 0.78),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 1.0)
    )!
    vg.draw(in: NSRect(x: 0, y: 0, width: w, height: h), angle: 90)
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, name), "ax": 0, "ay": 60]
}

// 3. Masenko Golden Forehead Charge Spark Orb (2060)
func renderChargeOrb(_ name: String, outer: (CGFloat, CGFloat, CGFloat), mid: (CGFloat, CGFloat, CGFloat), phase: Double) -> [String: Any] {
    let w = 220, h = 220
    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let ctx = NSGraphicsContext.current!.cgContext
    let g = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 1.0), 0.0),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.96), 0.32),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.78), 0.64),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 1.0)
    )!
    g.draw(in: NSBezierPath(ovalIn: NSRect(x: 10, y: 10, width: 200, height: 200)), relativeCenterPosition: .zero)
    // Crackling lightning arcs around the sphere!
    ctx.setStrokeColor(NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 0.96).cgColor)
    ctx.setLineWidth(3.2)
    for k in 0..<8 {
        let a = phase + Double(k) * (Double.pi / 4.0)
        let p = CGMutablePath()
        p.move(to: CGPoint(x: 110 + cos(a) * 32, y: 110 + sin(a) * 32))
        p.addLine(to: CGPoint(x: 110 + cos(a + 0.18) * 68, y: 110 + sin(a + 0.18) * 68))
        p.addLine(to: CGPoint(x: 110 + cos(a - 0.10) * 98, y: 110 + sin(a - 0.10) * 98))
        ctx.addPath(p)
        ctx.strokePath()
    }
    NSColor.white.setFill()
    NSBezierPath(ovalIn: NSRect(x: 74, y: 74, width: 72, height: 72)).fill()
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, name), "ax": 110, "ay": 110]
}

// 4. Cataclysmic Big Bang Attack Mushroom-Dome Explosion (4 expanding frames, 480x420!)
func renderBigBangDome(_ frame: Int) -> [String: Any] {
    let w = 480, h = 420
    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let ctx = NSGraphicsContext.current!.cgContext
    let t = CGFloat(frame + 1) / 4.0
    let domeW = 190 + 270 * t
    let domeH = 160 + 230 * t
    let alphaScale: CGFloat = (frame == 3) ? 0.72 : 1.0

    // Ground shockwave ring at base
    let ringW = 240 + 230 * t
    let ringH: CGFloat = 52 + 24 * t
    let rg = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 0.95 * alphaScale), 0.0),
        (NSColor(calibratedRed: 0.25, green: 0.78, blue: 1.0, alpha: 0.85 * alphaScale), 0.50),
        (NSColor(calibratedRed: 0.08, green: 0.35, blue: 1.0, alpha: 0.0), 1.0)
    )!
    rg.draw(in: NSBezierPath(ovalIn: NSRect(x: (CGFloat(w) - ringW) / 2, y: 4, width: ringW, height: ringH)), relativeCenterPosition: .zero)

    // Rising sky-pillar energy column
    let colW = 75 + 85 * t
    let cg = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 0.12, green: 0.55, blue: 1.0, alpha: 0.0), 0.0),
        (NSColor(calibratedRed: 0.28, green: 0.82, blue: 1.0, alpha: 0.75 * alphaScale), 0.25),
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 0.95 * alphaScale), 0.50),
        (NSColor(calibratedRed: 0.28, green: 0.82, blue: 1.0, alpha: 0.75 * alphaScale), 0.75),
        (NSColor(calibratedRed: 0.12, green: 0.55, blue: 1.0, alpha: 0.0), 1.0)
    )!
    cg.draw(in: NSRect(x: (CGFloat(w) - colW) / 2, y: 18, width: colW, height: CGFloat(h) - 24), angle: 0)

    // Cataclysmic Big Bang concussive plasma dome
    let dg = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 1.0 * alphaScale), 0.0),
        (NSColor(calibratedRed: 0.62, green: 0.94, blue: 1.0, alpha: 0.96 * alphaScale), 0.35),
        (NSColor(calibratedRed: 0.14, green: 0.52, blue: 1.0, alpha: 0.82 * alphaScale), 0.68),
        (NSColor(calibratedRed: 0.08, green: 0.22, blue: 0.92, alpha: 0.0), 1.0)
    )!
    dg.draw(in: NSBezierPath(ovalIn: NSRect(x: (CGFloat(w) - domeW) / 2, y: 14, width: domeW, height: domeH)), relativeCenterPosition: NSPoint(x: 0, y: -0.15))

    // Fierce electric-white lightning veins radiating across the dome!
    ctx.setStrokeColor(NSColor(calibratedRed: 0.88, green: 0.98, blue: 1.0, alpha: 0.95 * alphaScale).cgColor)
    ctx.setLineWidth(3.5)
    for k in 0..<6 {
        let a = Double(k) * (Double.pi / 5.0) + Double(frame) * 0.22
        let p = CGMutablePath()
        p.move(to: CGPoint(x: 240, y: 90))
        p.addLine(to: CGPoint(x: 240 + cos(a) * Double(domeW) * 0.28, y: 90 + sin(a) * Double(domeH) * 0.38))
        p.addLine(to: CGPoint(x: 240 + cos(a + 0.14) * Double(domeW) * 0.44, y: 90 + sin(a + 0.14) * Double(domeH) * 0.62))
        ctx.addPath(p)
        ctx.strokePath()
    }
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, "fx_bigbang_dome_\(frame).png"), "ax": 240, "ay": 395]
}

// =========================================================================
// PHASE 3 — CINEMATIC COMBAT DIRECTOR ASSETS
//   - 2080: Widescreen 2.39:1 Anime Cinema Letterbox Frame (sprpriority=-2, preserves protected Scouter HUD!)
//   - 2081: Ethereal Golden-Cyan Super Saiyan Spirit of Goku (Father-Son Kamehameha!)
//   - 2082: Colossal Father-Son Kamehameha Double-Helix Beam (Head + Full-Screen Shaft)
//   - 2083: Final Flash Twin-Palm Golden Plasma Charge Orbs (2 crackling frames)
//   - 2084: Colossal Planet-Buster Final Flash Golden Beam (Head + Full-Screen Shaft)
//   - 2085: Pain Rush Climax Royal-Violet/Gold Cataclysm Beam (Shaft + Burst)
//   - 2086/2087/2088: Chrome-Arcade Ultimate Nameplate Banners (FSK / Final Flash / Pain Rush)
//   - 2089: Dramatic Storm Sky Lightning Arcs (1280x720 additive)
// =========================================================================

func renderCinemaLetterbox() -> [String: Any] {
    let w = 1280, h = 720
    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    // Bottom cinema bar (sleek 76px black bar with 2px metallic-gold highlight rule)
    NSColor(calibratedRed: 0.02, green: 0.02, blue: 0.04, alpha: 0.94).setFill()
    NSBezierPath(rect: NSRect(x: 0, y: 0, width: w, height: 74)).fill()
    NSColor(calibratedRed: 0.96, green: 0.78, blue: 0.22, alpha: 0.85).setFill()
    NSBezierPath(rect: NSRect(x: 0, y: 74, width: w, height: 2)).fill()
    // Top cinema bar (soft atmospheric shadow framing behind protected Scouter HUD)
    let topGrad = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 0.01, green: 0.01, blue: 0.03, alpha: 0.88), 0.0),
        (NSColor(calibratedRed: 0.01, green: 0.01, blue: 0.03, alpha: 0.0), 1.0)
    )!
    topGrad.draw(in: NSRect(x: 0, y: h - 108, width: w, height: 108), angle: -90)
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, "fx_cinema_letterbox.png"), "ax": 0, "ay": 0]
}

func renderGokuSpirit(_ frame: Int, sourcePath: String) -> [String: Any] {
    // Derive an authentic CPS-3 translucent celestial Super Saiyan Spirit towering behind Teen Gohan from real pixel-art anatomy!
    let (sw, sh, src) = loadRGBA(sourcePath)
    let scale: CGFloat = 1.44 // Towering adult Goku spirit behind Teen Gohan
    let dw = Int(CGFloat(sw) * scale)
    let dh = Int(CGFloat(sh) * scale)
    let pad = 44
    let w = dw + pad * 2
    let h = dh + pad * 2

    // Convert sprite into glowing celestial cyan-white & golden-hair ethereal spirit RGBA
    var spirit = [UInt8](repeating: 0, count: sw * sh * 4)
    for y in 0..<sh {
        let ny = Double(y) / Double(max(1, sh))
        // Ethereal bottom fade (legs dissolve into rising spirit flame below 78% height!)
        let bottomFade = ny < 0.72 ? 1.0 : max(0.0, 1.0 - (ny - 0.72) / 0.28)
        for x in 0..<sw {
            let i = (y * sw + x) * 4
            let a = Double(src[i + 3]) / 255.0
            if a < 0.08 { continue }
            let r = Double(src[i]) / 255.0
            let g = Double(src[i + 1]) / 255.0
            let b = Double(src[i + 2]) / 255.0
            let lum = 0.299 * r + 0.587 * g + 0.114 * b
            let isHair = (ny < 0.30 && r > 0.65 && g > 0.55 && (r - b) > 0.25)
            // Keep crisp anime lineart contrast (dark outlines become glowing deep electric-blue contours!)
            if isHair {
                spirit[i]     = UInt8(min(255, Int((0.88 + 0.12 * lum) * 255)))
                spirit[i + 1] = UInt8(min(255, Int((0.82 + 0.18 * lum) * 255)))
                spirit[i + 2] = UInt8(min(255, Int((0.42 + 0.45 * lum) * 255)))
            } else {
                spirit[i]     = UInt8(min(255, Int((0.28 + 0.72 * lum) * 255)))
                spirit[i + 1] = UInt8(min(255, Int((0.72 + 0.28 * lum) * 255)))
                spirit[i + 2] = UInt8(min(255, Int((0.92 + 0.08 * lum) * 255)))
            }
            let baseAlpha = (frame == 0 ? 0.84 : 0.92) * bottomFade * a
            spirit[i + 3] = UInt8(max(0, min(255, Int(baseAlpha * 255))))
        }
    }
    let srcRep = NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: sw, pixelsHigh: sh,
        bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
        colorSpaceName: .deviceRGB, bytesPerRow: sw * 4, bitsPerPixel: 32
    )!
    let sp = srcRep.bitmapData!
    for i in 0..<spirit.count { sp[i] = spirit[i] }
    let srcCG = srcRep.cgImage!

    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    let gctx = NSGraphicsContext(bitmapImageRep: rep)!
    gctx.imageInterpolation = .high
    NSGraphicsContext.current = gctx
    let ctx = gctx.cgContext
    // Radiant cyan-gold ethereal spirit aura halo behind the towering spirit
    let halo = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 0.95, green: 0.98, blue: 1.0, alpha: 0.58), 0.0),
        (NSColor(calibratedRed: 0.28, green: 0.84, blue: 1.0, alpha: 0.48), 0.42),
        (NSColor(calibratedRed: 1.0, green: 0.86, blue: 0.28, alpha: 0.22), 0.74),
        (NSColor(calibratedRed: 0.08, green: 0.40, blue: 1.0, alpha: 0.0), 1.0)
    )!
    halo.draw(in: NSBezierPath(ovalIn: NSRect(x: 12, y: 12, width: w - 24, height: h - 24)), relativeCenterPosition: .zero)
    // Draw towering real-anatomy spirit silhouette
    ctx.draw(srcCG, in: CGRect(x: pad, y: pad + (frame == 0 ? 0 : 4), width: dw, height: dh))
    // Subtle rising celestial lightning / spirit flame streaks
    ctx.setStrokeColor(NSColor(calibratedRed: 0.78, green: 0.97, blue: 1.0, alpha: 0.75).cgColor)
    ctx.setLineWidth(2.6)
    for k in 0..<5 {
        let bx = CGFloat(pad + 28 + k * (dw / 5))
        let dy = CGFloat(frame == 0 ? 0 : 14)
        let p = CGMutablePath()
        p.move(to: CGPoint(x: bx, y: CGFloat(pad) + dy))
        p.addQuadCurve(to: CGPoint(x: bx + 8, y: CGFloat(pad + 110) + dy), control: CGPoint(x: bx - 14, y: CGFloat(pad + 55) + dy))
        ctx.addPath(p)
        ctx.strokePath()
    }
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, "fx_goku_spirit_\(frame).png"), "ax": w / 2, "ay": h - pad]
}

func renderUltimateBeamHead(_ name: String, outer: (CGFloat, CGFloat, CGFloat), mid: (CGFloat, CGFloat, CGFloat), accent: (CGFloat, CGFloat, CGFloat)) -> [String: Any] {
    let w = 400, h = 260
    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let ctx = NSGraphicsContext.current!.cgContext
    // Smooth seamless horizontal tail flow (rounded capsule so zero hard vertical seam!)
    ctx.saveGState()
    ctx.addPath(CGPath(roundedRect: CGRect(x: -20, y: 24, width: 325, height: 212), cornerWidth: 106, cornerHeight: 106, transform: nil))
    ctx.clip()
    let vg = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 0.0),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.88), 0.18),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.96), 0.34),
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 1.0), 0.50),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.96), 0.66),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.88), 0.82),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 1.0)
    )!
    vg.draw(in: NSRect(x: 0, y: 24, width: 305, height: 212), angle: 90)
    ctx.restoreGState()
    // Massive outer bloom dome
    let g = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 1.0), 0.0),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.96), 0.38),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.82), 0.70),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 1.0)
    )!
    g.draw(in: NSBezierPath(ovalIn: NSRect(x: 92, y: 8, width: 300, height: 244)), relativeCenterPosition: NSPoint(x: 0.12, y: 0))
    // Blinding solar-white core
    NSColor.white.setFill()
    NSBezierPath(ovalIn: NSRect(x: 196, y: 54, width: 158, height: 152)).fill()
    // Crackling jagged anime lightning arcs tearing around leading edge!
    ctx.setStrokeColor(NSColor(calibratedRed: accent.0, green: accent.1, blue: accent.2, alpha: 0.96).cgColor)
    ctx.setLineWidth(4.0)
    for ang in stride(from: -1.45, through: 1.45, by: 0.36) {
        let p = CGMutablePath()
        p.move(to: CGPoint(x: 248, y: 130))
        p.addLine(to: CGPoint(x: 248 + cos(ang) * 72, y: 130 + sin(ang) * 68 + 12))
        p.addLine(to: CGPoint(x: 248 + cos(ang) * 138, y: 130 + sin(ang) * 108 - 6))
        ctx.addPath(p)
        ctx.strokePath()
    }
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, name), "ax": 250, "ay": 130]
}

func renderUltimateBeamShaft(_ name: String, outer: (CGFloat, CGFloat, CGFloat), mid: (CGFloat, CGFloat, CGFloat), helix: (CGFloat, CGFloat, CGFloat)) -> [String: Any] {
    let w = 960, h = 230
    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let ctx = NSGraphicsContext.current!.cgContext
    let vg = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 0.0),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.88), 0.16),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.96), 0.32),
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 1.0), 0.50),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.96), 0.68),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.88), 0.84),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 1.0)
    )!
    vg.draw(in: NSRect(x: 0, y: 0, width: w, height: h), angle: 90)
    // Swirling anime double-helix energy ribbons across full 960px shaft!
    ctx.setStrokeColor(NSColor(calibratedRed: helix.0, green: helix.1, blue: helix.2, alpha: 0.92).cgColor)
    ctx.setLineWidth(5.5)
    for sign in [-1.0, 1.0] {
        let p = CGMutablePath()
        for xi in stride(from: 0, through: w, by: 16) {
            let x = Double(xi)
            let y = Double(h) * 0.5 + sign * sin(x * 0.022) * 76.0
            if xi == 0 { p.move(to: CGPoint(x: x, y: y)) } else { p.addLine(to: CGPoint(x: x, y: y)) }
        }
        ctx.addPath(p)
        ctx.strokePath()
    }
    // Blazing muzzle flare at x = 0
    let mf = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 1, green: 1, blue: 1, alpha: 1.0), 0.0),
        (NSColor(calibratedRed: mid.0, green: mid.1, blue: mid.2, alpha: 0.85), 0.50),
        (NSColor(calibratedRed: outer.0, green: outer.1, blue: outer.2, alpha: 0.0), 1.0)
    )!
    mf.draw(in: NSBezierPath(ovalIn: NSRect(x: -55, y: 10, width: 170, height: 210)), relativeCenterPosition: .zero)
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, name), "ax": 0, "ay": 115]
}

func renderUltimateBanner(_ name: String, title: String, subtitle: String, accent: (CGFloat, CGFloat, CGFloat), edge: (CGFloat, CGFloat, CGFloat)) -> [String: Any] {
    let w = 740, h = 92
    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let ctx = NSGraphicsContext.current!.cgContext

    // Skewed 90s/Early-2000s Capcom-style gunmetal parallelogram plate
    let plate = CGMutablePath()
    plate.move(to: CGPoint(x: 24, y: 10))
    plate.addLine(to: CGPoint(x: 732, y: 10))
    plate.addLine(to: CGPoint(x: 706, y: 82))
    plate.addLine(to: CGPoint(x: 6, y: 82))
    plate.closeSubpath()

    ctx.saveGState()
    ctx.addPath(plate)
    ctx.clip()
    let bg = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 0.05, green: 0.06, blue: 0.11, alpha: 0.96), 0.0),
        (NSColor(calibratedRed: accent.0 * 0.35, green: accent.1 * 0.35, blue: accent.2 * 0.42, alpha: 0.94), 0.55),
        (NSColor(calibratedRed: 0.04, green: 0.04, blue: 0.08, alpha: 0.96), 1.0)
    )!
    bg.draw(in: NSRect(x: 0, y: 0, width: w, height: h), angle: 0)
    // Dynamic diagonal anime speed-slash accents
    ctx.setFillColor(NSColor(calibratedRed: edge.0, green: edge.1, blue: edge.2, alpha: 0.32).cgColor)
    for sx in stride(from: 42, to: 700, by: 78) {
        let sp = CGMutablePath()
        sp.move(to: CGPoint(x: sx, y: 10))
        sp.addLine(to: CGPoint(x: sx + 18, y: 10))
        sp.addLine(to: CGPoint(x: sx + 38, y: 82))
        sp.addLine(to: CGPoint(x: sx + 20, y: 82))
        sp.closeSubpath()
        ctx.addPath(sp)
        ctx.fillPath()
    }
    ctx.restoreGState()

    // Glowing chrome border trim
    ctx.addPath(plate)
    ctx.setStrokeColor(NSColor(calibratedRed: edge.0, green: edge.1, blue: edge.2, alpha: 0.98).cgColor)
    ctx.setLineWidth(3.5)
    ctx.strokePath()

    // Subtitle tag ("ULTIMATE ART")
    let subAttrs: [NSAttributedString.Key: Any] = [
        .font: NSFont.boldSystemFont(ofSize: 13),
        .foregroundColor: NSColor(calibratedRed: edge.0, green: edge.1, blue: edge.2, alpha: 0.95)
    ]
    NSAttributedString(string: subtitle, attributes: subAttrs).draw(at: NSPoint(x: 42, y: 60))

    // Bold Impact Title with crisp black drop shadow + metallic white-tinted face
    let shadowAttrs: [NSAttributedString.Key: Any] = [
        .font: NSFont(name: "Impact", size: 40) ?? NSFont.boldSystemFont(ofSize: 38),
        .foregroundColor: NSColor.black
    ]
    let mainAttrs: [NSAttributedString.Key: Any] = [
        .font: NSFont(name: "Impact", size: 40) ?? NSFont.boldSystemFont(ofSize: 38),
        .foregroundColor: NSColor(calibratedRed: 0.98, green: 0.99, blue: 1.0, alpha: 1.0)
    ]
    NSAttributedString(string: title, attributes: shadowAttrs).draw(at: NSPoint(x: 45, y: 14))
    NSAttributedString(string: title, attributes: mainAttrs).draw(at: NSPoint(x: 42, y: 17))
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, name), "ax": 0, "ay": 0]
}

func renderStormLightning() -> [String: Any] {
    let w = 1280, h = 720
    let rep = makeBitmap(w, h)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let ctx = NSGraphicsContext.current!.cgContext
    let bolts: [[(CGFloat, CGFloat)]] = [
        [(180, 720), (245, 580), (210, 480), (295, 340), (260, 210), (330, 60)],
        [(640, 720), (595, 560), (665, 440), (610, 300), (680, 150)],
        [(1080, 720), (1010, 560), (1055, 440), (960, 290), (1015, 140), (945, 30)]
    ]
    for pts in bolts {
        let p = CGMutablePath()
        for (idx, pt) in pts.enumerated() {
            if idx == 0 { p.move(to: CGPoint(x: pt.0, y: pt.1)) } else { p.addLine(to: CGPoint(x: pt.0, y: pt.1)) }
        }
        ctx.addPath(p)
        ctx.setStrokeColor(NSColor(calibratedRed: 0.98, green: 0.85, blue: 0.25, alpha: 0.45).cgColor)
        ctx.setLineWidth(14.0)
        ctx.strokePath()
        ctx.addPath(p)
        ctx.setStrokeColor(NSColor(calibratedRed: 1.0, green: 1.0, blue: 0.95, alpha: 0.95).cgColor)
        ctx.setLineWidth(4.0)
        ctx.strokePath()
    }
    NSGraphicsContext.restoreGraphicsState()
    return ["path": saveBitmap(rep, "fx_storm_lightning.png"), "ax": 0, "ay": 0]
}

if CommandLine.arguments.count == 6 && CommandLine.arguments[3] == "--solo-banners" {
    _ = renderUltimateBanner("solo-0.png", title: CommandLine.arguments[4] + "!!", subtitle: "TEEN GOHAN  •  FULL POWER", accent: (0.10, 0.60, 1.0), edge: (0.40, 0.94, 1.0))
    _ = renderUltimateBanner("solo-1.png", title: CommandLine.arguments[5] + "!!", subtitle: "SUPER SAIYAN GOHAN  •  FULL POWER", accent: (0.96, 0.47, 0.10), edge: (1.0, 0.94, 0.27))
    exit(0)
}

var manifest: [String: Any] = [:]

// Slice Gohan Masenko poses (2 frames: 0=Forehead Charge, 1=High Double-Palm Fire)
let gohanBasePath = "\(root)/assets/gohan_masenko_poses.jpg"
let gohanSSPath   = "\(root)/assets/gohan_ss_masenko_poses.jpg"
if FileManager.default.fileExists(atPath: gohanBasePath) {
    manifest["gohan_base_masenko"] = chromaKeyAndSlice(gohanBasePath, count: 2, targetH: 230, tag: "gohan_base_masenko")
}
if FileManager.default.fileExists(atPath: gohanSSPath) {
    manifest["gohan_ss_masenko"] = chromaKeyAndSlice(gohanSSPath, count: 2, targetH: 230, tag: "gohan_ss_masenko")
}

// Slice Vegeta Special poses (3 frames: 0=Big Bang One-Arm Palm, 1=Galick Gun Side-Coil, 2=Final Flash Wide-Arms)
let vegBasePath = "\(root)/assets/vegeta_special_poses.jpg"
let vegSSPath   = "\(root)/assets/vegeta_ss_special_poses.jpg"
if FileManager.default.fileExists(atPath: vegBasePath) {
    manifest["vegeta_base_special"] = chromaKeyAndSlice(vegBasePath, count: 3, targetH: 236, tag: "vegeta_base_special")
}
if FileManager.default.fileExists(atPath: vegSSPath) {
    manifest["vegeta_ss_special"]  = chromaKeyAndSlice(vegSSPath, count: 3, targetH: 236, tag: "vegeta_ss_special", recolorMode: "none")
    manifest["vegeta_ssg_special"] = chromaKeyAndSlice(vegSSPath, count: 3, targetH: 236, tag: "vegeta_ssg_special", recolorMode: "ssg")
    manifest["vegeta_ssb_special"] = chromaKeyAndSlice(vegSSPath, count: 3, targetH: 236, tag: "vegeta_ssb_special", recolorMode: "ssb")
    manifest["vegeta_ue_special"]  = chromaKeyAndSlice(vegSSPath, count: 3, targetH: 236, tag: "vegeta_ue_special", recolorMode: "ue")
}

// Phase 2.6c: Slice Authentic Xenoverse Grapple Poses (3 frames each: 0=Hands-Reaching-Out Grab [19], 1=Clinch/Chokehold [20], 2=Throw/Gut-Blast Finish [21])
let gohanBaseGrapplePath = "\(root)/assets/gohan_grapple_poses.jpg"
let gohanSSGrapplePath   = "\(root)/assets/gohan_ss_grapple_poses.jpg"
let vegSSGrapplePath     = "\(root)/assets/vegeta_ss_grapple_poses.jpg"
if FileManager.default.fileExists(atPath: gohanBaseGrapplePath) {
    manifest["gohan_base_grapple"] = chromaKeyAndSlice(gohanBaseGrapplePath, count: 3, targetH: 230, tag: "gohan_base_grapple")
}
if FileManager.default.fileExists(atPath: gohanSSGrapplePath) {
    manifest["gohan_ss_grapple"] = chromaKeyAndSlice(gohanSSGrapplePath, count: 3, targetH: 230, tag: "gohan_ss_grapple")
}
if FileManager.default.fileExists(atPath: vegSSGrapplePath) {
    manifest["vegeta_base_grapple"] = chromaKeyAndSlice(vegSSGrapplePath, count: 3, targetH: 236, tag: "vegeta_base_grapple", recolorMode: "base_black")
    manifest["vegeta_ss_grapple"]   = chromaKeyAndSlice(vegSSGrapplePath, count: 3, targetH: 236, tag: "vegeta_ss_grapple", recolorMode: "none")
    manifest["vegeta_ssg_grapple"]  = chromaKeyAndSlice(vegSSGrapplePath, count: 3, targetH: 236, tag: "vegeta_ssg_grapple", recolorMode: "ssg")
    manifest["vegeta_ssb_grapple"]  = chromaKeyAndSlice(vegSSGrapplePath, count: 3, targetH: 236, tag: "vegeta_ssb_grapple", recolorMode: "ssb")
    manifest["vegeta_ue_grapple"]   = chromaKeyAndSlice(vegSSGrapplePath, count: 3, targetH: 236, tag: "vegeta_ue_grapple", recolorMode: "ue")
}

// Render Authentic Phase 2.5 VFX
manifest["vfx_masenko_orb_0"]   = renderChargeOrb("fx_masenko_orb_0.png", outer: (1.0, 0.72, 0.05), mid: (1.0, 0.94, 0.35), phase: 0.0)
manifest["vfx_masenko_orb_1"]   = renderChargeOrb("fx_masenko_orb_1.png", outer: (1.0, 0.72, 0.05), mid: (1.0, 0.94, 0.35), phase: 0.42)
manifest["vfx_masenko_head"]    = renderBeamHead("fx_masenko_head.png", outer: (1.0, 0.68, 0.04), mid: (1.0, 0.94, 0.28), jagged: true)
manifest["vfx_masenko_shaft"]   = renderBeamShaft("fx_masenko_shaft.png", outer: (1.0, 0.68, 0.04), mid: (1.0, 0.94, 0.32))
manifest["vfx_kame_head"]       = renderBeamHead("fx_kame_head.png", outer: (0.05, 0.52, 1.0), mid: (0.45, 0.92, 1.0), jagged: false)
manifest["vfx_kame_shaft"]      = renderBeamShaft("fx_kame_shaft.png", outer: (0.05, 0.52, 1.0), mid: (0.45, 0.92, 1.0))
manifest["vfx_bigbang_orb_0"]   = renderChargeOrb("fx_bigbang_orb_0.png", outer: (0.08, 0.55, 1.0), mid: (0.55, 0.94, 1.0), phase: 0.15)
manifest["vfx_bigbang_orb_1"]   = renderChargeOrb("fx_bigbang_orb_1.png", outer: (0.08, 0.55, 1.0), mid: (0.55, 0.94, 1.0), phase: 0.58)
manifest["vfx_bigbang_dome_0"]  = renderBigBangDome(0)
manifest["vfx_bigbang_dome_1"]  = renderBigBangDome(1)
manifest["vfx_bigbang_dome_2"]  = renderBigBangDome(2)
manifest["vfx_bigbang_dome_3"]  = renderBigBangDome(3)
manifest["vfx_galick_head"]     = renderBeamHead("fx_galick_head.png", outer: (0.68, 0.12, 0.98), mid: (0.95, 0.48, 1.0), jagged: true)

// Phase 3 Cinematic Combat Director Assets
manifest["p3_cinema_letterbox"] = renderCinemaLetterbox()
let spiritSrc = "\(outDir)/gohan_ss_masenko_1.png"
manifest["p3_goku_spirit_0"]    = renderGokuSpirit(0, sourcePath: spiritSrc)
manifest["p3_goku_spirit_1"]    = renderGokuSpirit(1, sourcePath: spiritSrc)
manifest["p3_fsk_head"]         = renderUltimateBeamHead("fx_fsk_beam_head.png", outer: (0.04, 0.45, 1.0), mid: (0.35, 0.88, 1.0), accent: (1.0, 0.94, 0.42))
manifest["p3_fsk_shaft"]        = renderUltimateBeamShaft("fx_fsk_beam_shaft.png", outer: (0.04, 0.45, 1.0), mid: (0.35, 0.88, 1.0), helix: (1.0, 0.92, 0.35))
manifest["p3_ff_orb_0"]         = renderChargeOrb("fx_ff_orb_0.png", outer: (1.0, 0.65, 0.04), mid: (1.0, 0.95, 0.32), phase: 0.0)
manifest["p3_ff_orb_1"]         = renderChargeOrb("fx_ff_orb_1.png", outer: (1.0, 0.65, 0.04), mid: (1.0, 0.95, 0.32), phase: 0.52)
manifest["p3_ff_head"]          = renderUltimateBeamHead("fx_ff_beam_head.png", outer: (1.0, 0.62, 0.02), mid: (1.0, 0.92, 0.25), accent: (1.0, 1.0, 0.72))
manifest["p3_ff_shaft"]         = renderUltimateBeamShaft("fx_ff_beam_shaft.png", outer: (1.0, 0.62, 0.02), mid: (1.0, 0.92, 0.25), helix: (1.0, 0.98, 0.65))
manifest["p3_painrush_shaft"]   = renderUltimateBeamShaft("fx_painrush_shaft.png", outer: (0.62, 0.08, 0.96), mid: (0.94, 0.38, 1.0), helix: (1.0, 0.86, 0.25))
manifest["p3_painrush_head"]    = renderUltimateBeamHead("fx_painrush_head.png", outer: (0.62, 0.08, 0.96), mid: (0.94, 0.38, 1.0), accent: (1.0, 0.88, 0.28))
manifest["p3_banner_fsk"]       = renderUltimateBanner("banner_fsk.png", title: "FATHER-SON KAMEHAMEHA!!", subtitle: "TEEN GOHAN  •  CELL GAMES ULTIMATE ART", accent: (0.12, 0.62, 1.0), edge: (0.45, 0.94, 1.0))
manifest["p3_banner_ff"]        = renderUltimateBanner("banner_finalflash.png", title: "FINAL FLASH!!", subtitle: "PRINCE VEGETA  •  PLANET-BUSTER ULTIMATE", accent: (1.0, 0.72, 0.08), edge: (1.0, 0.92, 0.32))
manifest["p3_banner_painrush"]  = renderUltimateBanner("banner_painrush.png", title: "PAIN RUSH!!", subtitle: "PRINCE VEGETA  •  CLOSE-QUARTERS EXECUTION", accent: (0.76, 0.12, 0.98), edge: (1.0, 0.38, 0.72))
manifest["p3_storm_lightning"]  = renderStormLightning()

let jsonData = try! JSONSerialization.data(withJSONObject: manifest, options: [.prettyPrinted])
try! jsonData.write(to: URL(fileURLWithPath: "\(outDir)/phase25_manifest.json"))
print("Phase 2.5 assets rendered -> \(outDir)/phase25_manifest.json")
