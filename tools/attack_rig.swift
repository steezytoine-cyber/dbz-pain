// Bake attack keys from the project's existing pose sheets. Coordinates are in
// source texels, with positive y down. The face and hair share a rigid joint.
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

typealias Point = SIMD2<Double>
let dir = URL(fileURLWithPath: CommandLine.arguments[1])
let rgb = CGColorSpaceCreateDeviceRGB()
let format = CGImageAlphaInfo.premultipliedLast.rawValue
let size = 400
let origin = Point(168, 310)
func canvas(_ w:Int, _ h:Int) -> CGContext {
    CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,
              space:rgb,bitmapInfo:format)!
}
struct Joint {
    let start, end, x, y: Point
    init(_ p:Point, _ target:Point, _ degrees:Double) {
        let a = degrees * .pi / 180
        start = p
        end = target
        x = Point(cos(a),sin(a))
        y = Point(-sin(a),cos(a))
    }
    func callAsFunction(_ p:Point) -> Point { end+x*(p.x-start.x)+y*(p.y-start.y) }
}
func smooth(_ amount:Double) -> Double {
    let t = max(0,min(1,amount))
    return t*t*(3-2*t)
}
func mix(_ a:Point,_ b:Point,_ t:Double) -> Point { a+(b-a)*t }

struct Pose {
    let awakened:Bool
    let image: CGContext
    let armor: Bool
    let hip, shoulder, elbow, neck, knee: Point
    let ground: Double
    init(_ folder:URL, _ id:Int, _ v:Bool, _ ss2:Bool) {
        awakened = ss2
        armor = v
        let file = folder.appendingPathComponent("\(id).png")
        let src = CGImageSourceCreateImageAtIndex(CGImageSourceCreateWithURL(file as CFURL,nil)!,0,nil)!
        let w = src.width, h = src.height
        image = canvas(w,h)
        image.draw(src,in:CGRect(x:0,y:0,width:w,height:h))
        ground = Double(h-3)
        // Center of belt, driving shoulder, elbow, base of skull, support knee.
        let a:[Double]
        switch id {
        case 2: a = v ? [64,130,31,91,17,120,66,78,71,180] : [54,128,21,94,11,122,53,78,35,180]
        case 0,8: a = v ? [79,125,51,88,34,112,82,78,43,169] : [79,117,58,78,41,104,80,68,33,165]
        case 3: a = v ? [57,124,85,91,102,114,65,76,32,164] : [68,117,91,82,114,106,75,68,33,163]
        case 4: a = v ? [80,127,43,83,22,77,95,78,44,174] : [82,117,59,74,31,74,94,67,46,166]
        case 5: a = v ? [81,128,105,88,149,89,83,78,47,174] : [87,117,111,78,151,80,93,68,49,170]
        case 6: a = v ? [98,118,127,83,166,89,125,67,52,165] : [90,108,127,76,164,78,120,67,48,161]
        case 7: a = v ? [91,120,78,99,55,124,66,72,80,179] : [84,110,62,89,42,106,64,65,80,173]
        case 10: a = v ? [68,127,85,92,109,119,70,78,42,185] : [76,117,86,89,108,111,71,72,39,183]
        case 11: a = v ? [94,119,140,91,143,115,133,74,48,153] : [86,108,126,80,137,105,123,65,40,151]
        case 12: a = v ? [65,122,96,79,114,50,77,74,36,174] : [60,118,88,76,100,44,65,73,35,177]
        case 15: a = v ? [73,126,42,83,28,41,74,79,35,174] : [74,119,50,77,39,43,80,71,36,168]
        default: fatalError("Missing landmarks")
        }
        let shift = ss2 && id != 2 && id != 12 ? Point(-2,Double(h)-Double([0:222,8:222,3:200,4:221,5:223,6:217,7:235,10:237,11:198,12:241,15:229][id]!)) : .zero
        hip = Point(a[0],a[1])+shift
        shoulder = Point(a[2],a[3])+shift
        elbow = Point(a[4],a[5])+shift
        neck = Point(a[6],a[7])+shift
        knee = Point(a[8],a[9])+shift
    }
}

enum Support { case plant, flight, kick, floatingKick, leap, leadStep, rearStep, stride, surge, float }
struct Key {
    let source:Int
    let support:Support
    let shift:Point
    let lean, arm, forearm, trailing, shin:Double
    init(_ id:Int,_ mode:Support,_ x:Double,_ y:Double,_ lean:Double,_ arm:Double = 0,
         _ forearm:Double = 0,_ trailing:Double = 0,_ shin:Double = 0) {
        source=id; support=mode; shift=Point(x,y)
        self.lean=lean; self.arm=arm; self.forearm=forearm
        self.trailing=trailing; self.shin=shin
    }
}

// Arms and support leg use absolute angles. The kick uses the arm column for
// the striking leg. Weight settles after extension, then the elbow comes home.
func attacks(_ v:Bool) -> [Key] {
    [
        Key(4,.plant,v ? -3 : -8,v ? 4 : 10,v ? 4 : -7),              // 38 load
        Key(5,.plant,v ? 7 : 4,1,v ? 6 : 3,v ? -6 : 4,v ? -7 : 6),   // 39 jab
        Key(5,.plant,v ? 11 : 9,2,v ? 10 : 7,4,9),                    // 40 reach
        Key(5,.plant,0,5,-3,15,-36),                                  // 41 return
        Key(6,.plant,7,v ? 8 : 2,5,v ? 15 : -8,v ? 18 : -10),         // 42 cross
        Key(6,.plant,13,v ? 10 : 0,9,v ? 11 : -12,v ? 9 : -13),       // 43 drive
        Key(3,.plant,v ? 4 : -6,6,v ? 8 : -5),                        // 44 crouch
        Key(12,.leap,9,0,v ? 13 : 7,v ? 18 : 12,v ? 23 : 15),         // 45 launcher
        Key(12,.leap,12,v ? -5 : -14,v ? 9 : 0,2,-3,6,12),           // 46 lift
        Key(12,.leap,6,-12,-5,-9,-14,12,20),                         // 47 apex
        Key(11,.leap,5,-4,v ? 8 : -12,0,0,9,15),                     // 48 pursuit
        Key(10,.leap,3,-3,v ? 8 : -5,0,0,7,13),                      // 49 chamber
        Key(4,.flight,-4,0,v ? 4 : -10,0,0,6,12),                    // 50 air load
        Key(5,.flight,6,0,6,v ? 5 : -11,v ? 7 : -14,7,16),           // 51 air jab
        Key(5,.flight,13,2,12,v ? 9 : -5,v ? 12 : -6,14,21),         // 52 carry
        Key(6,.flight,10,0,8,v ? -9 : 8,v ? -10 : 12,12,22),         // 53 recatch
        Key(7,.floatingKick,5,2,-8,v ? 3 : -8,0,30,39),              // 54 air kick
        Key(7,.floatingKick,7,0,-13,v ? -3 : -14,0,39,48),           // 55 sweep
        Key(7,.floatingKick,1,4,-4,16,0,26,34),                      // 56 fold
        Key(15,.flight,-5,-6,-14,0,0,6,12),                          // 57 spike load
        v ? Key(7,.floatingKick,7,0,-14,24,0,35,42)
          : Key(6,.flight,6,0,22,30,37,15,34),                       // 58 spike
        v ? Key(7,.floatingKick,10,4,-9,40,0,43,52)
          : Key(6,.flight,13,8,32,43,54,20,41),                      // 59 follow
        Key(11,.leap,3,1,12,0,0,18,31),                              // 60 dive
        Key(7,.kick,v ? 9 : 4,1,v ? -9 : -4,v ? 7 : -3),             // 61 ribs
        Key(7,.kick,7,0,-13,v ? -8 : -12),                            // 62 high
        Key(7,.kick,2,2,-4,15),                                       // 63 release
        Key(6,.plant,8,2,4,-9,-13),                                   // 64 high drive
        Key(5,.plant,7,9,9,14,17),                                    // 65 shovel
        Key(6,.plant,13,9,11,7,10),                                   // 66 step
        Key(4,.plant,3,4,9,0,0),                                      // 67 recoil
        Key(10,.leap,3,-4,13,0,0,16,23),                              // 68 knee
        Key(7,.floatingKick,4,0,-15,v ? -14 : 8,0,37,45),             // 69 return kick
        Key(5,.flight,0,3,1,18,-24,10,16),                            // 70 pullback
        Key(12,.leap,8,4,16,26,30,0,0),                               // 71 rising short
        // Transitions. Both fighters use their own original silhouette.
        Key(0,.plant,v ? 5 : 2,5,v ? 8 : 5),                       // 72 load
        Key(3,.plant,v ? 9 : 7,3,v ? 15 : 11),                     // 73 push
        Key(11,.leap,5,-1,v ? 10 : 2,0,0,4,6),                     // 74 drive
        Key(11,.leap,8,v ? -3 : -8,v ? 14 : 7,0,0,13,19),          // 75 glide
        Key(11,.leap,1,-1,v ? 6 : -5,0,0,-6,-10),                  // 76 gather
        Key(3,.plant,-4,3,v ? -7 : -12),                           // 77 rear weight
        Key(8,.plant,-6,4,v ? -5 : -9),                            // 78 brake
        Key(8,.flight,-5,0,v ? -6 : -12,0,0,-9,-14),               // 79 evade
        Key(10,.leap,-6,-4,v ? -9 : -16,0,0,-10,-16),              // 80 tuck
        Key(8,.flight,1,2,4,0,0,7,11),                             // 81 air guard
        Key(8,.plant,3,3,5),                                       // 82 brace
        Key(0,.leadStep,4,-2,v ? 6 : 3),                           // 83 lead step
        Key(0,.rearStep,-2,1,v ? 3 : 0),                           // 84 pass
        Key(0,.plant,-4,3,-5),                                     // 85 settle
        Key(10,.leap,0,-3,-2,0,0,-5,-8),                           // 86 float
        Key(10,.leap,2,1,9,0,0,18,24),                             // 87 descent
        // Directional heavy keys. Keep the pelvis low on shin strikes and
        // rotate the kicking leg independently of the counterbalancing torso.
        Key(7,.kick,6,6,-8,v ? 27 : 32),                           // 88 low arc
        Key(7,.kick,9,10,-4,v ? 38 : 42),                          // 89 shin
        Key(7,.kick,4,0,-17,v ? -29 : -22),                        // 90 high heel
        Key(7,.kick,-6,1,-19,v ? -38 : -31),                       // 91 high crest
        Key(6,.plant,15,4,14,v ? 6 : -5,v ? 9 : -7),               // 92 shoulder drive
        Key(6,.plant,7,16,18,v ? 24 : 21,v ? 28 : 23),             // 93 body blow
        Key(5,.plant,0,2,-9,-16,-23),                              // 94 check
        Key(12,.plant,-4,2,-7,19,33),                              // 95 short hook
        Key(12,.leap,3,-9,-8,4,10,-12,-20),                        // 96 back rise
        Key(10,.leap,12,-8,21,0,0,28,42),                         // 97 knee drive
        Key(6,.flight,11,4,24,32,41,15,28),                       // 98 overhand
        Key(7,.floatingKick,-3,-4,-16,-20,0,-9,-15)               // 99 fade heel
    ]
}

// Ultra Ego holds his arms below his ribs, offers his chin, then throws from
// the hip. 2 is the unguarded walking torso. Its hands extend past the belt.
// Gohan has mastered the first golden form. He stays in guard and lets
// his lead shoulder start the combination. SSJ2 attacks from rest instead.
func gohanKeys(_ defaults:[Key], _ second:Bool) -> [Key] {
    var keys = defaults
    func set(_ pose:Int, _ key:Key) { keys[pose-38] = key }
    set(38, Key(4,.plant,-3,4,-3))
    set(39, Key(5,.plant,7,0,5,-3,-4))
    set(40, Key(5,.plant,12,1,8,0,2))
    set(41, Key(5,.plant,1,2,-4,9,-23))
    set(43, Key(6,.plant,14,3,11,-5,-4))
    set(45, Key(12,.leap,12,1,11,18,20))
    set(46, Key(12,.leap,14,-15,4,6,1,8,15))
    set(51, Key(5,.flight,9,0,8,-8,-11,10,18))
    set(61, Key(7,.kick,5,0,-7,-7))
    set(74, Key(11,.leap,7,-3,6,0,0,7,10))
    set(75, Key(11,.leap,11,-6,10,0,0,15,22))
    guard second else { return keys }

    // A straight to the solar plexus, short second punch, then no flourish.
    set(39, Key(5,.plant,12,7,9,11,13))
    set(40, Key(5,.plant,18,9,12,12,14))
    set(41, Key(5,.plant,5,5,3,17,-29))
    set(42, Key(6,.plant,13,0,8,-12,-14))
    set(43, Key(6,.plant,19,-1,11,-14,-18))
    set(45, Key(12,.leap,16,3,14,28,31))
    set(46, Key(12,.leap,18,-22,2,2,-6,10,18))
    set(47, Key(12,.leap,13,-17,-7,-12,-18,15,21))
    set(51, Key(5,.flight,15,-1,9,-13,-10,16,24))
    set(52, Key(5,.flight,17,1,13,4,8,22,26))
    set(53, Key(6,.flight,16,1,11,8,11,20,32))
    set(54, Key(7,.floatingKick,9,1,-6,-6,0,34,46))
    set(55, Key(7,.floatingKick,13,0,-12,-12,0,46,53))
    set(58, Key(6,.flight,7,-3,16,16,20,10,27))
    set(59, Key(6,.flight,18,10,36,47,55,24,44))
    set(61, Key(7,.kick,9,1,-3,2))
    set(62, Key(7,.kick,12,-1,-13,-18))
    set(65, Key(5,.plant,17,14,13,16,20))
    set(66, Key(6,.plant,16,4,11,6,9))
    set(74, Key(11,.leap,10,0,8,0,0,12,19))
    set(75, Key(11,.leap,14,-5,15,0,0,20,29))
    set(76, Key(11,.leap,6,1,4,0,0,6,15))
    // Keep the neck and hair rigid as the arms and support leg move.
    keys += [
        Key(2,.plant,0,0,0,0,0,0),       // 100 still
        Key(2,.plant,0,-1,0,1,-1,0),
        Key(2,.plant,0,-2,0,2,-2,-1),
        Key(2,.plant,0,-1,0,1,0,-1),
        Key(2,.plant,2,1,3,-3,1,2),      // 104 gather
        Key(2,.plant,5,4,10,-9,-5,3),
        Key(2,.plant,-5,0,-9,6,3,-1),    // 106 draw away
        Key(2,.leadStep,3,-2,2,7,6,0),
        Key(2,.rearStep,-2,0,-1,-5,-5,1),
        Key(2,.plant,1,0,1,3,1,1),
        Key(2,.float,0,-4,0,0,0,0),      // 110 hover
        Key(2,.float,0,0,2,3,-3,1),
        Key(2,.surge,7,0,24,22,20,5),    // 112 arms trailing
        Key(2,.surge,11,0,32,31,30,5),
        Key(2,.plant,3,6,6,5,-2,1),      // 114 settle
        Key(2,.plant,-1,2,-2,3,-2,3)
    ]
    return keys
}

func ultraEgoKeys(_ defaults:[Key]) -> [Key] {
    var frames = defaults
    func set(_ index:Int, _ key:Key) { frames[index-38] = key }
    // Two short straights: up under the jaw, then down through the ribs.
    set(38, Key(4,.plant,-10,8,-11))
    set(39, Key(5,.plant,9,6,10,-14,-19))
    set(40, Key(5,.plant,15,1,14,-8,-11))
    set(41, Key(5,.plant,6,6,7,16,-21))
    set(42, Key(6,.plant,10,9,13,13,22))
    set(43, Key(6,.plant,18,8,15,7,11))
    set(44, Key(3,.plant,-6,8,-7))
    set(45, Key(12,.leap,15,0,20,26,13))
    set(46, Key(12,.leap,17,-7,8,-2,-12,14,23))
    set(47, Key(12,.leap,10,-10,-8,-15,-19,19,28))
    set(48, Key(11,.leap,13,-2,18,0,0,14,26))
    set(49, Key(10,.leap,6,-3,2,0,0,-8,-14))
    set(50, Key(4,.flight,-10,3,-8,0,0,13,25))
    set(51, Key(5,.flight,11,8,15,-11,-16,25,32))
    set(52, Key(5,.flight,18,1,16,4,9,31,38))
    set(53, Key(6,.flight,13,4,13,-3,-14,21,28))
    set(54, Key(7,.floatingKick,11,1,-16,-15,0,40,53))
    set(55, Key(7,.floatingKick,13,5,-8,6,0,33,41))
    set(56, Key(7,.floatingKick,5,6,-5,18,0,31,41))
    set(58, Key(7,.floatingKick,11,-5,-17,18,0,38,52))
    set(59, Key(7,.floatingKick,18,9,-4,47,0,48,53))
    set(60, Key(11,.leap,10,6,21,0,0,23,35))
    set(61, Key(7,.kick,14,4,-13,11))
    set(62, Key(7,.kick,13,0,-20,-16))
    set(63, Key(7,.kick,6,6,-7,19))
    // A high shoulder, a short shovel, and a committed overhand finish.
    set(64, Key(6,.plant,6,2,1,-16,-22))
    set(65, Key(5,.plant,13,13,13,6,10))
    set(66, Key(6,.plant,20,10,17,11,16))
    set(67, Key(4,.plant,11,8,17))
    set(68, Key(10,.leap,12,-8,17,0,0,22,37))
    set(69, Key(7,.floatingKick,9,-5,-19,-23,0,40,51))
    set(70, Key(5,.flight,-3,7,-5,22,-28,16,27))
    set(71, Key(12,.leap,15,10,23,35,40,9,20))
    set(72, Key(0,.plant,12,9,14))
    set(73, Key(3,.plant,16,6,20))
    set(74, Key(11,.leap,12,0,17,0,0,11,16))
    set(75, Key(11,.leap,17,-6,22,0,0,24,30))
    set(76, Key(11,.leap,8,-2,11,0,0,3,9))
    set(77, Key(3,.plant,-10,5,-12))
    set(78, Key(8,.plant,-11,3,-9))
    set(79, Key(8,.flight,-10,4,-11,0,0,-15,-22))
    set(80, Key(10,.leap,-9,-7,-16,0,0,-13,-22))
    set(86, Key(10,.leap,7,-6,-6,0,0,8,19))
    set(87, Key(10,.leap,13,3,18,0,0,20,33))
    set(88, Key(7,.kick,14,5,-11,24))
    set(89, Key(7,.kick,17,10,-6,39))
    set(90, Key(7,.kick,11,0,-20,-25))
    set(91, Key(7,.kick,-2,2,-22,-40))
    set(92, Key(6,.plant,21,5,19,9,12))
    set(93, Key(6,.plant,16,16,20,19,24))
    set(94, Key(5,.plant,-4,4,-12,-20,-28))
    set(95, Key(12,.plant,3,7,-10,27,38))
    set(96, Key(12,.leap,-10,-9,-12,9,15,-17,-25))
    set(97, Key(10,.leap,16,-11,25,0,0,32,48))
    set(98, Key(6,.flight,18,5,26,28,40,26,38))
    set(99, Key(7,.floatingKick,-10,-7,-23,-26,0,-15,-21))
    // Chest, neck and both fists move on separate arcs. Only gait frames
    // release the planted feet. The last four keys are the dash and hover.
    frames += [
        Key(2,.plant,0,1,-4,4,2,9),           // 100 watch
        Key(2,.plant,1,-1,-5,7,0,9),
        Key(2,.plant,2,-4,-6,10,-2,7),
        Key(2,.plant,2,-5,-6,12,-4,6),
        Key(2,.plant,1,-2,-5,9,-2,8),
        Key(2,.plant,0,1,-3,6,1,10),
        Key(2,.plant,-7,6,-11,18,-12,-4),     // 106 chin thrown up
        Key(2,.plant,-3,0,-10,15,-8,-1),
        Key(2,.plant,2,-3,-7,11,-4,6),
        Key(2,.plant,6,2,0,7,0,9),
        Key(2,.plant,9,5,5,4,5,10),          // 110 invite the next blow
        Key(2,.leadStep,5,2,3,11,7,6),
        Key(2,.stride,4,-5,3,1,10,8),
        Key(2,.rearStep,2,0,4,-7,16,6),
        Key(2,.stride,-2,-3,-6,8,-6,8),
        Key(2,.plant,-6,3,-9,4,-5,10),
        Key(2,.surge,8,6,21,31,12,4),        // 116 shoulder first
        Key(2,.surge,13,0,30,43,22,2),
        Key(2,.float,0,1,-6,15,-8,6),
        Key(2,.float,1,-5,-8,19,-11,8)
    ]
    return frames
}

enum Layer { case all, chest, legs, jab, openChest }
func paint(_ pose:Pose, _ key:Key, _ layer:Layer, _ result:CGContext, ego:Bool = false, palms:Int = 0) {
    let pixels = pose.image.data!.assumingMemoryBound(to:UInt32.self)
    let w = pose.image.width, h = pose.image.height
    let hip = pose.hip
    let jab = layer == .jab || layer == .openChest
    let relaxed = key.source == 2 || jab
    let heightAboveGround = relaxed ? (key.support == .stride ? 104.0 : 100.0) : key.support == .flight || key.support == .floatingKick ? 108 : pose.ground-hip.y
    let root = origin + key.shift - Point(0,heightAboveGround)
    let spine = Joint(hip,root,key.lean)
    let shoulder = Joint(pose.shoulder,spine(hip + Point(20,-41)),key.arm)
    let glove = Joint(pose.elbow,shoulder(pose.elbow),key.forearm)
    let neck = Joint(pose.neck,spine(pose.neck),jab ? 3 : relaxed ? key.trailing : key.lean*0.58)
    let frontPivot = pose.armor ? Point(94,91) : Point(75,97)
    let front = Joint(frontPivot,spine(frontPivot),key.forearm)
    let arm = Joint(pose.shoulder,spine(pose.shoulder),key.arm)
    let fore = Joint(pose.elbow,arm(pose.elbow),key.forearm)
    let rear = Joint(hip,root,relaxed ? (key.support == .surge ? 12 : 0) : key.trailing)
    let lower = Joint(pose.knee,rear(pose.knee),key.shin)
    let foot = Joint(hip,root,key.arm)
    let kick = key.source == 7
    let uppercut = key.source == 12
    let planted = key.support == .plant || key.support == .kick
    func vertex(_ p:Point, _ hand:Bool) -> Point {
        if layer == .jab {
            return mix(shoulder(p),glove(p),smooth((p.x-pose.elbow.x+9)/18))
        }
        if hand { return spine(p) }
        let d = p-hip
        var body = mix(spine(p),neck(p),smooth((pose.neck.y+7-p.y)/16))
        if relaxed && (layer == .chest || layer == .openChest) {
            if jab {return body}
            let hinge = smooth((p.y-87)/27)
            let outer = smooth((abs(d.x)-20)/16)
            var upper = mix(body, d.x<0 ? arm(p) : front(p), hinge*outer)
            if pose.awakened && palms == 0 {
                // Roll the trailing shoulder forward. Leave the jaw and belt anchored.
                let shoulder = smooth((-d.x-5)/23)*smooth((p.y-75)/14)
                let settle = 1-smooth((p.y-101)/57)
                upper += Point(5,2)*shoulder*settle
            }
            return upper
        }
        if uppercut || key.source == 5 || key.source == 6 {
            let elbow = uppercut ? pose.elbow.y-p.y : p.x-pose.elbow.x
            let strike = mix(arm(p),fore(p),smooth((elbow+9)/18))
            let weight = uppercut && pose.awakened
                ? smooth((p.x-77)/14) : smooth((p.x-pose.shoulder.x+3)/22)
            body = mix(body,strike,weight)
        }
        let bend = smooth((p.y-pose.knee.y+15)/30)
        let leg = mix(rear(p),lower(p),bend)
        var q = mix(body,leg,smooth((d.y+14)/32))
        if kick {
            // Rear glove is above and outside the belt. The supporting
            // thigh can rotate freely without dragging the elbow with it.
            if d.x < -23 && d.y < 19 { return spine(p) }
            // At steep shin-kick angles split along the empty row between
            // Vegeta's glove and thigh so the leg trim travels with the boot.
            if pose.armor && key.arm > 20 && key.support == .kick && d.x > 25 {
                return d.y < -29 && d.x < 66 ? spine(p) : foot(p)
            }
            if pose.armor && d.x > 12 && d.y < -25 && d.x < 69 {
                return mix(spine(p),p-hip+root,smooth((d.x-15)/33))
            }
            let thigh = smooth((d.x+2)/37)*smooth((d.y+60)/32)
            if d.y > 29 && d.x < 20 { return planted ? origin+d-Point(0,heightAboveGround) : leg }
            q = mix(q,foot(p),thigh)
        }
        if key.support == .leadStep || key.support == .rearStep {
            let pivot = smooth((p.y-hip.y-9)/72)
            let lead = smooth((d.x+18)/36)
            let swing = key.support == .leadStep ? lead : 1-lead
            let step = relaxed ? Point(key.support == .leadStep ? 12 : 19,-8) : Point(key.support == .leadStep ? 10 : 13,-6)
            q = mix(q, origin+d-Point(0,heightAboveGround)+step*swing, pivot)
        }
        if planted {
            let lock = smooth((p.y-pose.ground+68)/46)
            q = mix(q,origin+d-Point(0,heightAboveGround),lock)
        }
        if relaxed && !pose.armor && layer == .legs {
            let stance = key.support == .plant || key.support == .leadStep || key.support == .rearStep
            if stance {
                // Bring the knees under the hips, then plant both boot soles.
                let knee = smooth(d.y/44)*(1-smooth((d.y-46)/46))
                q.x -= d.x*0.25*smooth(d.y/70) + 13*knee*(d.x < 0 ? -1 : 1)
                if pose.awakened {
                    // Tuck the right knee under the belt and taper the loose gi.
                    // Fade out above the boots so the planted soles stay fixed.
                    let thigh = smooth(d.y/30)*(1-smooth((d.y-45)/34))
                    let right = smooth((-d.x-16)/43)
                    let outer = smooth((d.x-23)/31)
                    q.x += (6*right - 3*outer)*thigh
                }
                q.y -= 5*smooth(d.y/75)
                if key.support == .plant {
                    q.y += (p.x < pose.hip.x ? 9 : 1)*smooth((d.y-50)/45)
                }
            }
        }
        return q
    }
    let width=result.width, height=result.height
    let out = result.data!.assumingMemoryBound(to:UInt32.self)
    func triangle(_ origin:Point, _ b:Point, _ c:Point, _ tex:Point, _ step:Double) {
        let u=b-origin, v=c-origin
        if kick && pose.armor && key.arm > 20 && key.support == .kick && (abs(u.y) > 12 || abs(v.y) > 12) { return }
        let det = u.x*v.y - u.y*v.x
        if abs(det) < 0.001 { return }
        for y in Int(min(origin.y,b.y,c.y))...Int(max(origin.y,b.y,c.y)) where y>=0 && y<height {
            for x in Int(min(origin.x,b.x,c.x))...Int(max(origin.x,b.x,c.x)) where x>=0 && x<width {
                let d = Point(Double(x)+0.5,Double(y)+0.5)-origin
                let a = (d.x*v.y-d.y*v.x)/det, e = (u.x*d.y-u.y*d.x)/det
                if a < -0.00001 || e < -0.00001 || a+e > 1.00001 { continue }
                let tx=Int(tex.x+a*step), ty=Int(tex.y+e*step)
                // Discard the arms of the flight donor above its belt.
                if layer == .legs && Double(ty) < hip.y + (pose.armor ? 3 : 2)
                    && (Double(tx) < hip.x-16 || Double(tx) > hip.x+12) { continue }
                // Keep the hanging glove whole and cut the striking arm only
                // inside the deltoid. The donor's low fist must not survive.
                if layer == .jab && (tx < 110 || ty > 103 || ty < 74) {continue}
                if layer == .openChest && ty >= 84 && tx > 93 + min(8,(ty-84)/3) {continue}
                if layer == .openChest && ty >= 97 && tx > 87 - (ty-97)/3 {continue}
                if relaxed && (layer == .chest || layer == .openChest) {
                    if pose.armor && ty > 134 && (36...93).contains(tx) {continue}
                    if !pose.armor && ty > 131 && (22...79).contains(tx) {continue}
                    if palms > 0 && ((ty > 88 && tx < 20) || (ty > 99 && tx < 31)) {continue}
                    if palms == 2 && ty > 96 && tx > 74 {continue}
                }
                if relaxed && layer == .legs && key.support == .surge && tx>128 && ty<135 {continue}
                if tx>=0 && ty>=0 && tx<w && ty<h && pixels[ty*w+tx] != 0 { out[y*width+x] = pixels[ty*w+tx] }
            }
        }
    }
    let step=2
    for y in stride(from:0,to:h,by:step).reversed() {
        if layer == .legs && Double(y) < hip.y-6 { continue }
        if (layer == .chest || layer == .openChest) && Double(y) > hip.y+(relaxed ? 35 : 4) { continue }
        for x in stride(from:0,to:w,by:step) {
            let p=Point(Double(x),Double(y)), s=Double(step)
            let q=p+Point(repeating:s)

            let hand = ego && key.source == 4 && layer != .legs && x>=110 && y>96 && y<140
            let b=vertex(p+Point(s,0),hand), c=vertex(p+Point(0,s),hand)
            triangle(vertex(p,hand),b,c,p,s)
            triangle(vertex(q,hand),c,b,q,-s)
        }
    }
}

// A donor cuff sometimes grazes the belt cut. Discard only disconnected
// islands smaller than an ink detail, never outlines joined to the fighter.
func clearFragments(_ image:CGContext) {
    let pixels = image.data!.assumingMemoryBound(to:UInt32.self)
    var seen = [Bool](repeating:false,count:size*size)
    var island = [Int]()
    for i in 0..<(size*size) where !seen[i] && pixels[i] != 0 {
        seen[i] = true
        island.removeAll(keepingCapacity:true)
        island.append(i)
        var j=0
        while j < island.count {
            let p = island[j]
            j += 1
            precondition(p > size && p < size*(size-1) && p%size != 0 && p%size != size-1)
            for n in [p-1,p+1,p-size,p+size,p-size-1,p+size+1,p-size+1,p+size-1] {
                if !seen[n] && pixels[n] != 0 { island.append(n); seen[n]=true }
            }
        }
        if island.count < 60 { for p in island { pixels[p]=0 } }
    }
}

// The finishing hand is Gohan’s own right palm. The far arm hangs by
// his side on the final beam. Lift both arms only for the two-hand shot.
func thrust(_ folder:URL, _ result:CGContext, both:Bool, recoil:Int) {
    let file = folder.appendingPathComponent("17.png")
    let src = CGImageSourceCreateImageAtIndex(CGImageSourceCreateWithURL(file as CFURL,nil)!,0,nil)!
    let arm = canvas(src.width,src.height)
    arm.draw(src,in:CGRect(x:0,y:0,width:src.width,height:src.height))
    let pixels = arm.data!.assumingMemoryBound(to:UInt32.self)
    let dst = result.data!.assumingMemoryBound(to:UInt32.self)
    let width = result.width
    // Clip along the sleeve, bicep and cuff. Ignore the second hand
    // immediately beyond the first three fingertips on a single thrust.
    precondition(arm.width >= 174 && arm.height > 96)
    for x in 50..<(both ? 174 : 154) {
        let top = x < 79 ? 68+(x-53)/3 : x < 111 ? 79 : x < 132 ? 74 : 55
        let bottom = x < 68 ? 92 : 96
        for y in top...bottom {
            if !both && ((x >= 149 && y > 76) || (x >= 151 && y > 69)) {continue}
            if !both && x < 62 && y > 88 {continue}
            let color = pixels[y*arm.width+x]
            if color == 0 {continue}
            let tx = 133 + (x-53) + recoil*(x-53)/100
            let ty = 173 + (y-70) - (x-53)/24
            dst[ty*width+tx] = color
        }
    }
}

func render(_ folder:URL) {
    let name = folder.lastPathComponent
    let v = name.hasPrefix("vegeta")
    let group = Int(name.split(separator:"_").last!)! % 500
    let second = !v && group == 200
    let ego = v && group == 400
    var keys = attacks(v)
    if ego { keys = ultraEgoKeys(keys) }
    if !v && group > 0 { keys = gohanKeys(keys,second) }
    if second {
        keys += [Key(2,.plant,0,0,0), Key(2,.plant,0,0,0), Key(2,.plant,0,0,0)]
    }
    let sources = Dictionary(uniqueKeysWithValues:Set(keys.map{$0.source}).map {
        ($0,Pose(folder,$0,v,second))
    })
    for (i,key) in keys.enumerated() {
        let result = canvas(size,size)
        if ego && key.source == 5 {
            paint(sources[key.support == .flight ? 10 : 0]!,key,.legs,result)
            paint(sources[2]!,key,.openChest,result)
            paint(sources[5]!,key,.jab,result)
        } else if key.source == 2 {
            let legs = key.support == .stride ? 2 : key.support == .surge ? 11 : key.support == .float ? 10 : 0
            paint(sources[legs]!,key,.legs,result)
            let hands = second && i+38 >= 116 ? (i+38 == 118 ? 2 : 1) : 0
            paint(sources[2]!,key,.chest,result,ego:ego,palms:hands)
        } else if key.support == .flight {
            paint(sources[10]!,key,.legs,result)
            paint(sources[key.source]!,key,.chest,result,ego:ego)
        } else {
            paint(sources[key.source]!,key,.all,result,ego:ego)
        }
        if second && i+38 >= 116 {
            thrust(folder,result,both:i+38 == 118,recoil:i+38 == 117 ? -5 : 0)
        }
        clearFragments(result)
        let file = folder.appendingPathComponent("\(38+i).png")
        let output = CGImageDestinationCreateWithURL(file as CFURL,UTType.png.identifier as CFString,1,nil)!
        CGImageDestinationAddImage(output,result.makeImage()!,nil)
        precondition(CGImageDestinationFinalize(output))
    }
}
for folder in try FileManager.default.contentsOfDirectory(at:dir,includingPropertiesForKeys:nil) where folder.hasDirectoryPath {
    autoreleasepool { render(folder) }
}
