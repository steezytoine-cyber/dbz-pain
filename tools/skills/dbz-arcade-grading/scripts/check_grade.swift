// Validate opaque bank art before AIR zoom. This test does not grade screenshots.
import Foundation
import ImageIO
import CoreGraphics

func inspect(_ file: String) -> Bool {
    let url = URL(fileURLWithPath: file) as CFURL
    guard let src = CGImageSourceCreateWithURL(url,nil),
          let image = CGImageSourceCreateImageAtIndex(src,0,nil),
          image.width == 1440, image.height == 810 else {
        print("Expected a 1440x810 baked panel", file)
        return false
    }
    let ctx = CGContext(data:nil,width:1440,height:810,bitsPerComponent:8,bytesPerRow:5760,
        space:CGColorSpaceCreateDeviceRGB(), bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.draw(image, in:CGRect(x:0,y:0,width:1440,height:810))
    let bytes = ctx.data!.assumingMemoryBound(to:UInt8.self)
    var matches = 0, lit = 0, shaded = 0, low = 255, high = 0
    for y in stride(from:0,to:810,by:3) {
        for x in stride(from:0,to:1440,by:3) {
            let n = (y*1440+x)*4
            var ok = bytes[n+3] == 255
            var bright = 0, bottom = 0
            for k in 0..<3 {
                let channel = bytes[n+k]
                for delta in [4,8,5760,5764,5768] where channel != bytes[n+k+delta] { ok = false }
                bright += Int(channel)
                bottom += Int(bytes[n+k+11520])
            }
            if ok { matches += 1 }
            if bright > 135 {
                lit += 1
                if abs(Double(bottom)-Double(bright)*0.86) <= 8 { shaded += 1 }
            }
            low = min(low,bright/3)
            high = max(high,bright/3)
        }
    }
    print(file, "intact blocks", matches, "lit", lit, "screened", shaded, "range", low, high)
    return matches >= 128304 && lit > 0 && shaded*100 >= 97*lit && high-low > 20
}
let files = CommandLine.arguments.dropFirst()
if files.isEmpty || !files.map(inspect).allSatisfy({$0}) { exit(1) }
