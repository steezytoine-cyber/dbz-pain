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
func keysForFighter(armor: Bool) -> [Key] {
    var keys = [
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
    Key(-2, 2, 18, 16,-5, 12, 3,-4,-3, 5), // 34, eyes back on target
    Key(-4, 5, 24, 17, 6, 19, 6,-9,-6, 9), // 35, ribs tightening
    Key( 0, 0, 10,  7, 1, 21, -6,-9,8,10,-9), // 36, air compression
    Key( 0, 0,  4, 14, 8, 12,  4,-6,9,12,-55), // 37, first bounce
    ]
    if armor {
        // Vegeta braces through light hits, then his chest opens on a launch.
        keys[0] = Key(-3, 2, 16, 15,-7, 8, 3, 0,-3, 2)
        keys[1] = Key( 0, 4, -6, -2, 8,-7, 6,-7,-3, 7)
        keys[3] = Key(-8, 8, 24, 20, 6, 22, 10,-14,-8, 14)
        keys[6] = Key( 0, 0, -9, -6, 8, 14, 13, 8, 11, 14, -4)
    } else {
        // Gohan curls inward and brings the lead knee up sooner.
        keys[2] = Key(-6, 6, 22, 18, 8, 17, 9, -9, -8, 9)
        keys[3] = Key(-8, 10, 30, 22, 10, 22, 14,-19,-11,19)
        keys[7] = Key(0, 0, 16, 17,-8, 25,-10,-24, 15, 23)
    }
    return keys
}
let dir = URL(fileURLWithPath:CommandLine.arguments[1])
let pad = 84
let format = CGImageAlphaInfo.premultipliedLast.rawValue
let space = CGColorSpaceCreateDeviceRGB()

// A small cel layer in the head's local coordinates, before the neck rotation.
// Jaw and eyes follow different beats. Form changes keep their own brows and visor.
enum Face {
    case brace, clench, breath, cry, wince, stunned, focus, down, grin, laugh
}
let gohanFaces: [Face] = [
    .brace, .clench, .breath, .wince, .focus, .cry, .stunned, .breath,
    .clench, .wince, .down, .breath, .focus, .brace, .wince, .clench
]
let vegetaFaces: [Face] = [
    .brace, .clench, .clench, .wince, .focus, .breath, .cry, .clench,
    .breath, .clench, .down, .wince, .focus, .brace, .breath, .clench
]

// Keep the first jolt and the grounded collapse. As his head comes
// around he finds his opponent again and spreads his arms for the reply.
let egoFaces: [Face] = [
    .grin, .clench, .grin, .clench, .laugh, .grin, .laugh, .grin,
    .clench, .wince, .down, .breath, .grin, .grin, .clench, .wince
]
func egoMotion(_ base:[Key]) -> [Key] {
    var k = base
    k[0] = Key(-3,1, 11,15, -11, 10, 3,0,-3,2)
    k[1] = Key(-3,4, -9,-5, 12,-11, 7,-7,-4,6)
    k[2] = Key(-4,4, 16,22, -6, 9, 7,-5,-6,8)
    k[3] = Key(-7,7, 24,19, 3,19, 8,-12,-7,11)
    k[4] = Key( 1,1, 7,12,-11, 2, 2,-4,-4,6)
    k[5] = Key( 2,0,-14, 9, 10,-6, 8, 8,5,9)
    k[6] = Key( 0,0,-10,-2, 12, 20, 13,8,11,14,-5)
    k[12] = Key(4,1, 17,22,-10, 2, 2,-4,-1,5)
    k[13] = Key(0,5, 21,16, 1,15,6,-9,-5,9)
    return k
}

func playFace(_ face: Face, in c: CGContext, armor: Bool, ss2: Bool, form: Int) {
    let ink = 0x301425, crease = 0x813B36, shade = 0xCB7760
    let cheek = armor ? 0xF6BE9C : 0xFFCCAA
    let light = 0xFFE1BE, tooth = 0xFFF4DE
    func fill(_ rgb: Int, _ vertices: [Double], alpha: CGFloat = 1) {
        c.setFillColor(red: CGFloat(rgb >> 16)/255, green: CGFloat((rgb >> 8)&255)/255,
                       blue: CGFloat(rgb&255)/255, alpha: alpha)
        c.move(to: CGPoint(x: vertices[0], y: vertices[1]))
        for i in stride(from: 2, to: vertices.count, by: 2) {
            c.addLine(to: CGPoint(x: vertices[i], y: vertices[i+1]))
        }
        c.closePath()
        c.fillPath()
    }
    c.saveGState()
    c.translateBy(x: 0,y: CGFloat(c.height))
    c.scaleBy(x: 1,y: -1)
    c.saveGState()
    if armor {
        c.translateBy(x: 48,y: 51)
        c.rotate(by: -0.60)
    } else {
        c.translateBy(x: ss2 ? 60 : 47.5, y: ss2 ? 53 : 49.5)
        c.rotate(by: -0.27)
    }
    // Cheek plane, jaw and lower lip shadow. The nose stays above the top edge.
    fill(cheek, [-8,-4, -5,-6.4, 3,-6.7, 7,-4.8, 7,5, 4,7, -5.5,6.8, -8,3])
    fill(cheek, [-7,-4, 5,-6, 7.3,2, 5,6.8, -5,6, -7.7,3])
    fill(light, [3,-4, 6,-4, 6,2, 4,2],alpha:0.44)
    switch face {
    case .grin, .laugh:
        // Uneven corners and a bright tooth line stay legible at game scale.
        let jaw = face == .laugh ? 5.8 : 3.3
        fill(shade, [-7,-1, -4,3, 1,jaw+1, 5,2, 8,-6, 7,1, 4,jaw+1, 0,jaw+2, -5,4])
        fill(ink, [-7,-2, -3,-0.6, 2,-1.6, 7,-5.4, 6,0, 3,jaw, -1,jaw, -5,2])
        fill(tooth, [-5,-0.5, -2,0.5, 2,-0.6, 6,-3.4, 4,0, 1,1.5, -3,1.9])
        if face == .laugh {
            fill(0xD24750, [-3,3.2, 0,2.5, 3,2.8, 1,4.9, -1,4.6])
        }
        fill(crease, [6,-5.6, 8,-6.8, 7,0])
        fill(crease, [-2,jaw+1, 3,jaw+0.7, 1,jaw+2])
    case .brace, .focus, .down:
        let lift = face == .focus ? -1.5 : (face == .down ? 0.8 : -0.4)
        fill(shade, [-5,2, -1,2.8, 3,1.8, 2,3.4, -2,3.8])
        fill(ink, [-6,1.6, -2,lift, 2,lift-0.5, 5,lift+1, 2,lift+1, -2,lift+1.5, -5,2.2])
        if face == .brace { fill(crease, [-6,0, -5,0, -5,2, -6,3]) }
    case .clench, .wince:
        let gap = face == .clench ? 0.0 : 1.4
        fill(crease, [-7,0, -4,-3, 3,-3.6, 6,-1, 6,2, -3,4+gap, -6,3])
        fill(ink, [-7,1, -4,-2.7, 3,-3, 6,-1, 5,2.6+gap, -5,3.7+gap])
        fill(tooth, [-5.6,1, -3,-1.6, 3,-1.9, 4.7,0.2, 1,0.6, -3,1.6])
        fill(0xF1CEBD, [-4,2.1+gap, 2,1+gap, 4,1+gap, 4,2+gap, -3,3+gap])
        fill(shade, [-3,5+gap, 3,4+gap, 1,5.4+gap])
    case .breath, .stunned, .cry:
        let wide = face == .cry
        let spread = wide ? 1.0 : (face == .stunned ? 0.78 : 0.61)
        c.scaleBy(x: spread, y: wide ? 1 : 0.78)
        fill(crease, [-7,1, -6,-3, -3,-5, 3,-5, 6,-3, 6,4, 3,6, -4,6, -7,4])
        fill(ink, [-6,0, -4,-3, 3,-4, 5,-2, 5,3, 3,5, -4,5, -6,3])
        fill(0xAC4254, [-4,4, -1,1, 3,1, 4,4, 1,5])
        fill(0xF48B82, [-3,4, 0,2, 3,2, 0,4])
        fill(tooth, [-5,-1, -3,-3.5, 2,-4, 4,-2, 0,-2, -3,-1])
        fill(shade, [-4,6, 1,7, 4,6, 0,8])
    }
    c.restoreGState()

    // The eye on the near cheek carries the reaction even in a small sprite.
    // Vegeta faces the opposite way in his recoil drawing. Never cover the lens.
    c.saveGState()
    if armor {
        c.translateBy(x: 35.8, y: 45.5)
        c.rotate(by: 0.10)
    } else {
        c.translateBy(x: ss2 ? 50 : 37, y: ss2 ? 45 : 42.3)
        c.rotate(by: ss2 ? -0.22 : -0.46)
    }
    let open = face == .grin || face == .laugh || face == .stunned || face == .focus || face == .brace
    let iris = form == 0 ? 0x211728 : (form == 200 && armor ? 0xA2293B :
                (form == 400 ? 0x823AC7 : 0x087771))
    let brow = armor && form == 400 ? 0xCD7B64 : form == 0 ? 0x221224 : (armor && form >= 200 ? 0x5B293C : 0x86512D)
    c.scaleBy(x: armor ? 0.72 : 1, y: armor ? 0.8 : 1)
    fill(armor ? 0xD79074 : 0xECA882, [-5,-1, 3,-2, 6,-1, 5,3, -4,3])
    if open {
        let lid = face == .stunned ? -2.5 : -0.2
        fill(ink, [-5,lid-0.5, 1,lid-0.7, 5,0, 3,2.8, -2,3.3])
        fill(tooth, [-3.6,lid+0.8, 1,lid+0.6, 4,0.5, 2,2.3, -2,2.3])
        let gaze = armor ? -1.3 : 1.5
        fill(iris, [gaze-1,lid, gaze+1.1,lid, gaze+1,1.8, gaze-0.8,1.7])
        fill(brow, [-6,lid-3.5, -1,lid-2.6, 5,-1, 4,0, -2,lid-1, -5,lid-1.5])
    } else {
        fill(ink, [-5,2, -2,-0.6, 4,-1.2, 5,0.6, -1,0.9])
        fill(crease, [-4,3, 1,1, 4,2, 0,2])
        fill(brow, [-6,-4, -3,-4.5, 4,-2, 5,-1, -2,-2])
    }
    c.restoreGState()
    if armor && form != 0 {
        // The second eye is only exposed in the transformed drawings.
        c.saveGState()
        c.translateBy(x: 48.0, y: 37.3)
        c.rotate(by: -0.61)
        fill(cheek, [-6,0, -1,-3, 5,-3, 6,2, -1,4, -5,3])
        if open {
            fill(ink, [-5,0, 0,-1.4, 5,-1.9, 3,2.5, -2,2.6])
            fill(tooth, [-4,0.5, 3,-0.8, 2,1.7, -2,2])
            fill(iris, [-3,0, -1,-0.8, -1,1.7, -2,1.6])
            fill(brow, [-6,-1, 1,-4, 5,-4, 5,-2.6, -5,0])
        } else {
            fill(ink, [-5,1, 1,-1, 5,0, 2,0.8, -4,2])
            fill(crease, [-2,2.5, 2,1, 5,2.5])
        }
        c.restoreGState()
    }
    c.restoreGState()
}

func animate(_ url: URL) {
    let source = CGImageSourceCreateWithURL(url as CFURL,nil)!
    let image = CGImageSourceCreateImageAtIndex(source,0,nil)!
    let w = image.width, h = image.height
    let texture = CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:space,bitmapInfo:format)!

    let pixels = texture.data!.assumingMemoryBound(to:UInt32.self)
    let armor = url.lastPathComponent.hasPrefix("vegeta")
    let offset = !armor && w > 160 ? V(11,2) : V.zero
    let hip = (armor ? V(87,110) : V(79,111)) + offset
    let neck = (armor ? V(59,60) : V(50,65)) + offset
    let shoulder = (armor ? V(32,77) : V(24,84)) + offset
    let front = (armor ? V(102,63) : V(81,82)) + offset
    let knee = (armor ? V(81,155) : V(60,176)) + offset
    let lead = (armor ? V(132,137) : V(116,165)) + offset
    let bank = Int(url.deletingPathExtension().lastPathComponent.split(separator:"_").last!)!
    let form = bank % 500
    let ego = armor && form == 400
    let faces = ego ? egoFaces : armor ? vegetaFaces : gohanFaces
    let shared = keysForFighter(armor: armor)
    let keys = ego ? egoMotion(shared) : shared
    precondition(keys.count == faces.count)
    for (i,key) in keys.enumerated() {
        let bounds = CGRect(x:0, y:0, width:w, height:h)
        texture.clear(bounds)
        texture.draw(image, in:bounds)
        playFace(faces[i], in:texture, armor:armor, ss2:!armor && form == 200, form:form)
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
            // Cut between the inside elbow and the ribs, not through the belt.
            let elbow = shoulder + (armor ? V(6,20) : V(3,17))
            let reach = min(1, max(0, (cell.y - elbow.y + (armor ? 0 : 3)) / (armor ? 14 : 15)))
            let rearEdge = elbow.x + (armor ? 1 : 3) + reach*(armor ? 24 : 15)
            let left = smooth((elbow.x + 10 - p.x)/15) * smooth((p.y - shoulder.y + 5)/21)
            let right = smooth((p.x - front.x + 5)/22) * smooth((p.y - front.y + 10)/24)
            chest += (bones[2].apply(p)-chest) * left
            chest += (bones[3].apply(p)-chest) * right
            let leg = smooth((p.x - (knee.x + lead.x)*0.5 + 11)/24)
            let shin = smooth((p.y - knee.y + 12)/24)
            let ankle = smooth((p.y - lead.y + 10)/23)
            let rear = back.apply(p)*(1-shin) + bones[6].apply(p)*shin
            let fore = thigh.apply(p)*(1-ankle) + bones[7].apply(p)*ankle
            // Keep the hands on a separate mesh island from the knees.
            let rearHand = cell.y < hip.y + (armor ? 23 : 31) && cell.x < rearEdge
            let leadHand = cell.y < hip.y + (armor ? -6 : 2) && cell.x > front.x + 12
            // The fingertips should follow the wrist rigidly even near the belt.
            let hand = rearHand ? smooth((p.y - elbow.y + 5)/10) : 0
            chest += (bones[2].apply(p)-chest)*hand
            let torso = max(upper,max(rearHand ? max(hand,left) : 0,leadHand ? right : 0))
            var out = roll.apply(chest*torso + (rear*(1-leg) + fore*leg)*(1-torso))
            if i < 5 || i == 12 || i == 13 {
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
        let size=2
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
        // Keep isolated texels at the moving elbow seam out of the silhouette.
        var flecks: [Int] = []
        for n in (width+1)..<(width*(height-1)-1) where out[n] != 0 {
            if out[n-1] == 0 && out[n+1] == 0 && out[n-width] == 0 && out[n+width] == 0 {
                flecks.append(n)
            }
        }
        for n in flecks { out[n] = 0 }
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
