import AppKit

// A single caption below the shafts leaves both hands and the contest visible.
let args = CommandLine.arguments
let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 800, pixelsHigh: 90,
    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
    colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
let accent = args[4] == "purple" ? NSColor(red: 0.85, green: 0.63, blue: 1, alpha: 1)
                                 : NSColor(red: 1, green: 0.8, blue: 0.26, alpha: 1)
func plate(_ inset: CGFloat, _ color: NSColor) {
    let shape = NSBezierPath()
    shape.move(to: NSPoint(x: 8+inset, y: 6+inset))
    shape.line(to: NSPoint(x: 40+inset, y: 84-inset))
    shape.line(to: NSPoint(x: 792-inset, y: 84-inset))
    shape.line(to: NSPoint(x: 760-inset, y: 6+inset))
    shape.close()
    color.setFill()
    shape.fill()
}
plate(0,accent)
plate(3,NSColor(red: 0.035, green: 0.025, blue: 0.09, alpha: 1))
func draw(_ text: NSString, _ x: CGFloat, _ size: CGFloat, _ color: NSColor, _ width: CGFloat) {
    var pt = size
    while pt > 10 {
        let attr: [NSAttributedString.Key:Any] = [.font: NSFont.systemFont(ofSize: pt, weight: .heavy), .foregroundColor: color]
        let bounds = text.size(withAttributes: attr)
        if bounds.width < width {
            text.draw(at: NSPoint(x:x, y:45-bounds.height/2), withAttributes:attr)
            return
        }
        pt -= 1
    }
    fatalError("Caption too long")
}
draw(args[2] as NSString, 60, 25, accent, 185)
accent.setFill()
NSRect(x:260, y:25, width:3, height:40).fill()
draw(args[3] as NSString, 285, 34, .white, 455)
try bitmap.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:args[1]))
