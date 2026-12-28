// Offline skeletal animation for the existing fighter banks. Each bone rotates
// around its parent joint. The original boot baseline is the ground constraint.
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

typealias V = SIMD2<Double>
func rotate(_ p: V, _ angle: Double) -> V {
    let a = angle * .pi / 180
    return V(p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a))
}
struct Bone {
    let at, to, u, v: V
    init(_ pivot: V, _ target: V, _ angle: Double) {
        at = pivot
        to = target
        u = rotate(V(1,0), angle)
        v = V(-u.y,u.x)
    }
    func apply(_ p: V) -> V { to + u * (p.x - at.x) + v * (p.y - at.y) }
}
struct Key {
    let shift: V
    let spine, neck, rearArm, leadArm, rearHip, leadHip, rearShin, leadShin: Double
    let roll: Double
    init(_ dx:Double, _ dy:Double, _ s:Double, _ n:Double, _ a:Double, _ b:Double,
         _ h:Double, _ k:Double, _ r:Double, _ l:Double, _ rot:Double = 0) {
        shift = V(dx, dy)
        (spine,neck,rearArm,leadArm,rearHip,leadHip,rearShin,leadShin,roll) = (s,n,a,b,h,k,r,l,rot)
    }
}
// First recoil, chin snap, ribs folding in two beats, recoil release, lift,
// trailing feet, air tuck, falling, floor impact and rebound.
let keys = [
    Key(-3,2,  8, 12,-10, 12,  4,  0, -3,  2), // 22
    Key( 1,5, -9, -4, 14,-13,  8,-10, -5, 10),
    Key(-6,5, 19, 19,  6, 13,  9, -7, -8,  9),
    Key(-9,9, 27, 21, 10, 19, 13,-17,-11, 19),
    Key(-4,4, 14, 13,  2, 11,  6, -7, -6,  8),
    Key( 2,0,-13,  5,  7, -9,  7,  8,  5,  9),
    Key( 0,0, -8, -5, 10, 16, 16, 12, 16, 19),
    Key( 0,0, 13, 18, -9, 25,-13,-18, 17, 22),
    Key( 0,0,  5, 13,  8, 18,  8, -9, 12, 20,-21),
    Key( 0,0, 12, 16,-11, 11, -9,-12,  6,  4,-45),
    Key( 0,0,  6,  9,-12,  9, -7, -8,  4,  2,-68),
    Key( 0,0, 19, 17,-16, 30, -9,-21, 15, 21,-32),
]
let dir = URL(fileURLWithPath:CommandLine.arguments[1])
let pad = 84
let format = CGImageAlphaInfo.premultipliedLast.rawValue
let space = CGColorSpaceCreateDeviceRGB()

func animate(_ url: URL) {
    let source = CGImageSourceCreateWithURL(url as CFURL,nil)!
    let image = CGImageSourceCreateImageAtIndex(source,0,nil)!
    let w = image.width, h = image.height
    let texture = CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:space,bitmapInfo:format)!
    texture.draw(image,in:CGRect(x:0,y:0,width:w,height:h))
    let pixels = texture.data!.assumingMemoryBound(to:UInt32.self)
    let armor = url.lastPathComponent.hasPrefix("vegeta")
    let offset = !armor && w > 160 ? V(11,2) : V.zero
    let hip = (armor ? V(87,110) : V(79,111)) + offset
    let neck = (armor ? V(59,60) : V(50,65)) + offset
    let shoulder = (armor ? V(32,77) : V(24,84)) + offset
    let front = (armor ? V(102,63) : V(81,82)) + offset
    let knee = (armor ? V(81,155) : V(60,176)) + offset
    let lead = (armor ? V(132,137) : V(116,165)) + offset
    for (i,key) in keys.enumerated() {
        let root = hip + key.shift
        let spine = Bone(hip,root,key.spine)
        let back = Bone(hip,root,key.rearHip)
        let thigh = Bone(hip,root,key.leadHip)
        let bones = [spine, Bone(neck,spine.apply(neck),key.spine + key.neck),
                     Bone(shoulder,spine.apply(shoulder),key.rearArm),
                     Bone(front,spine.apply(front),key.leadArm), back, thigh,
                     Bone(knee,back.apply(knee),key.rearShin), Bone(lead,thigh.apply(lead),key.leadShin)]
        let roll = Bone(root,root,key.roll)
        func smooth(_ x:Double) -> Double {
            let t = min(1,max(0,x))
            return t*t*(3-2*t)
        }
        func vertex(_ p:V, _ cell:V) -> V {
            let upper = smooth((hip.y + 14 - p.y)/32)
            let head = smooth((neck.y + 8 - p.y)/18)
            var chest = spine.apply(p) * (1-head) + bones[1].apply(p) * head
            let left = smooth((shoulder.x + 27 - p.x)/16) * smooth((p.y - shoulder.y + 5)/24)
            let right = smooth((p.x - front.x + 5)/22) * smooth((p.y - front.y + 10)/24)
            chest += (bones[2].apply(p)-chest) * left
            chest += (bones[3].apply(p)-chest) * right
            let leg = smooth((p.x - (knee.x + lead.x)*0.5 + 11)/24)
            let shin = smooth((p.y - knee.y + 12)/24)
            let ankle = smooth((p.y - lead.y + 10)/23)
            let rear = back.apply(p)*(1-shin) + bones[6].apply(p)*shin
            let fore = thigh.apply(p)*(1-ankle) + bones[7].apply(p)*ankle
            // Keep the hands on a separate mesh island from the knees.
            let rearHand = cell.y < hip.y + (armor ? 23 : 31) && cell.x < shoulder.x + (armor ? 23 : 21)
            let leadHand = cell.y < hip.y + (armor ? -6 : 2) && cell.x > front.x + 12
            // The fingertips should follow the wrist rigidly even near the belt.
            let hand = rearHand ? smooth((p.y - shoulder.y - 17)/9) : 0
            chest += (bones[2].apply(p)-chest)*hand
            let torso = max(upper,max(rearHand ? max(hand,left) : 0,leadHand ? right : 0))
            var out = roll.apply(chest*torso + (rear*(1-leg) + fore*leg)*(1-torso))
            if i < 5 {
                let lock = smooth((p.y - Double(h) + 62)/45)
                out = out*(1-lock) + p*lock
            }
            return out + V(repeating:Double(pad))
        }

        // Rasterize a skinned mesh with nearest texels to retain the ink edges.
        let width = w + 2*pad, height = h + 2*pad
        let result = CGContext(data:nil,width:width,height:height,bitsPerComponent:8,bytesPerRow:width*4,space:space,bitmapInfo:format)!
        let out = result.data!.assumingMemoryBound(to:UInt32.self)
        func triangle(_ origin:V, _ b:V, _ c:V, _ tex:V, _ step:Double) {
            let u=b-origin, v=c-origin
            let det = u.x*v.y - u.y*v.x
            if abs(det) < 0.001 { return }
            for y in Int(min(origin.y,b.y,c.y))...Int(max(origin.y,b.y,c.y)) where y>=0 && y<height {
                for x in Int(min(origin.x,b.x,c.x))...Int(max(origin.x,b.x,c.x)) where x>=0 && x<width {
                    let d = V(Double(x)+0.5,Double(y)+0.5)-origin
                    let a = (d.x*v.y-d.y*v.x)/det, e = (u.x*d.y-u.y*d.x)/det
                    if a < -0.00001 || e < -0.00001 || a+e > 1.00001 { continue }
                    let tx=Int(tex.x+a*step), ty=Int(tex.y+e*step)
                    if tx>=0 && ty>=0 && tx<w && ty<h && pixels[ty*w+tx] != 0 { out[y*width+x] = pixels[ty*w+tx] }
                }
            }
        }
        let size=3
        for y in stride(from:0,to:h,by:size).reversed() {
            for x in stride(from:0,to:w,by:size) {
                let p=V(Double(x),Double(y)), s=Double(size)
                let q=p+V(repeating:s)
                let center=(p+q)*0.5
                let b=vertex(p+V(s,0),center), c=vertex(p+V(0,s),center)
                triangle(vertex(p,center),b,c,p,s)
                triangle(vertex(q,center),c,b,q,-s)
            }
        }
        let floor = (0..<height).reversed().first { y in (0..<width).contains { out[y*width+$0] != 0 } }!
        let axis = i < 5 || i >= 7 ? floor + 1 : pad + h - 3
        let name = url.deletingPathExtension().lastPathComponent + "-\(22+i)-\(axis).png"
        let file = CGImageDestinationCreateWithURL(dir.appendingPathComponent(name) as CFURL, UTType.png.identifier as CFString,1,nil)!
        CGImageDestinationAddImage(file,result.makeImage()!,nil)
        precondition(CGImageDestinationFinalize(file))
    }
}
for url in try FileManager.default.contentsOfDirectory(at:dir,includingPropertiesForKeys:nil) where url.pathExtension=="png" {
    animate(url)
}
